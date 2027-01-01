"""Opt-in Gemini structured predictions on allowlisted fictional fixtures only."""
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from engine import CLAIMS, summarize, render, NOTICE
from fixtures import cases

DEFAULT_MODEL = 'gemini-helium'
MODEL_PATTERN = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{0,100}$')

class ProviderError(RuntimeError):
    pass

def config():
    return os.environ.get('GEMINI_API_KEY', '').strip(), os.environ.get('GEMINI_MODEL', DEFAULT_MODEL).strip()

def availability():
    key, model = config()
    return {'configured': bool(key) and bool(MODEL_PATTERN.fullmatch(model)), 'provider':'Gemini', 'model':model if MODEL_PATTERN.fullmatch(model) else 'invalid',
            'scope':'Built-in fictional cases only; availability not yet checked against provider.'}

def built_in_snapshot(request):
    if not isinstance(request, dict) or set(request) != {'case_id','phase'}:
        raise ValueError('Expected only case_id and phase; arbitrary data is not accepted in LLM mode.')
    case_id, phase = request['case_id'], request['phase']
    if not isinstance(case_id,str) or not isinstance(phase,str) or phase not in ('initial','final'):
        raise ValueError('Invalid synthetic case or phase')
    task = next((t for t in cases() if t['initial']['case_id'] == case_id), None)
    if task is None:
        raise ValueError('Unknown synthetic case')
    return task[phase]

def schema():
    claims = {}
    for name in CLAIMS:
        value = {'type':'string','enum':['verified','unverified','unresolved_conflict']} if name=='identity_status' else {'type':'integer','minimum':0}
        claims[name] = {'type':'object', 'properties':{'value':value,'citations':{'type':'array','items':{'type':'string'}}},'required':['value','citations']}
    return {'type':'object','properties':{'claims':{'type':'object','properties':claims,'required':list(CLAIMS)}},'required':['claims']}

def request_model(snapshot):
    key, model = config()
    if not key:
        raise ProviderError('Gemini API key not configured. Set GEMINI_API_KEY in the terminal and restart the server.')
    if not MODEL_PATTERN.fullmatch(model):
        raise ProviderError('Invalid GEMINI_MODEL identifier.')
    prompt = (
        'You are evaluating FICTIONAL financial evidence, not identifying crime. Read only the supplied current snapshot. '
        'Calculate four claims independently: transaction_count = number of posted transactions; '
        'total_amount_cents = sum of posted amounts in integer cents; largest_amount_cents = max posted amount or zero; '
        'identity_status = verified if all records verified, unverified if all unverified, otherwise unresolved_conflict. '
        'Each of the three transaction claims must cite ALL current transaction records, including voids, using id@vVERSION. '
        'The identity claim must cite ALL current identity records in the same format. '
        'Respond only with the claims JSON matching the schema; do not add narrative or accuse anyone. Do not invent evidence. '
        '\nCurrent synthetic snapshot:\n' + json.dumps(snapshot, separators=(',',':'))
    )
    payload = {'contents':[{'parts':[{'text':prompt}]}],
               'generationConfig':{'responseMimeType':'application/json','responseJsonSchema':schema(),'maxOutputTokens':2048}}
    req = Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                  data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','x-goog-api-key':key},method='POST')
    try:
        with urlopen(req, timeout=45) as response:
            raw = json.loads(response.read(512*1024))
    except HTTPError as exc:
        messages={400:'Provider rejected the request; check model and key configuration.',
                  401:'Authentication failed; check your API key.',403:'Access denied; check project and model permissions.',
                  404:'Model unavailable; choose a supported GEMINI_MODEL.',429:'Rate limit or quota reached; stop and check your free quota.',
                  500:'Provider unavailable.',503:'Provider temporarily unavailable.'}
        raise ProviderError(messages.get(exc.code,f'Provider HTTP error {exc.code}.')) from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise ProviderError('Could not get a valid response from Gemini; check network access and try again.') from None
    try:
        candidate = raw['candidates'][0]
        if candidate.get('finishReason') not in ('STOP',None):
            raise ValueError
        text = ''.join(p['text'] for p in candidate['content']['parts'] if 'text' in p and not p.get('thought',False))
        parsed = json.loads(text)
    except (KeyError, IndexError, TypeError, ValueError):
        raise ProviderError('Gemini did not return complete structured JSON. No model output was accepted.') from None
    return parsed, model, raw.get('usageMetadata',{})

def validate_predictions(candidate):
    if not isinstance(candidate,dict) or set(candidate) != {'claims'} or not isinstance(candidate['claims'],dict) or set(candidate['claims']) != set(CLAIMS):
        raise ProviderError('Model output did not contain exactly the four required claims.')
    result = {}
    for name in CLAIMS:
        claim = candidate['claims'][name]
        if not isinstance(claim,dict) or set(claim) != {'value','citations'}:
            raise ProviderError('Model claim has an invalid shape.')
        value = claim['value']
        if name=='identity_status':
            if value not in ('verified','unverified','unresolved_conflict'):
                raise ProviderError('Model identity status is invalid.')
        elif type(value) is not int or not 0<=value<=2*10**14:
            raise ProviderError('Model amount or count is not a valid integer.')
        refs=claim['citations']
        if not isinstance(refs,list) or len(refs)>200 or any(not isinstance(r,str) or len(r)>120 for r in refs):
            raise ProviderError('Model citations are invalid.')
        result[name]={'value':value,'citations':sorted(refs)}
    return result

def llm_draft(request):
    snapshot = built_in_snapshot(request)
    reference = summarize(snapshot)
    raw, model, usage = request_model(snapshot)
    prediction = validate_predictions(raw)
    checks={}
    for name in CLAIMS:
        expected=reference['claims'][name]
        proposed=prediction[name]
        checks[name]={'value_correct':proposed['value']==expected['value'],
                      'citations_correct':proposed['citations']==expected['citations']}
        checks[name]['exact']=checks[name]['value_correct'] and checks[name]['citations_correct']
    exact = sum(c['exact'] for c in checks.values())
    accepted = exact == len(CLAIMS)
    # Never render an unverified prediction as if it were factual; return separately for research.
    claims=prediction if accepted else reference['claims']
    return {'case_id':snapshot['case_id'],'claims':claims,'narrative':render(claims),'notice':NOTICE,
            'llm':{'provider':'Gemini','model':model,'model_claims':prediction,'checks':checks,'exact':exact,'n_claims':len(CLAIMS),
                   'accepted':accepted,'source':'verified_model_claims' if accepted else 'deterministic_fallback',
                   'usage':{k:v for k,v in usage.items() if k in ('promptTokenCount','candidatesTokenCount','totalTokenCount') and type(v) is int} if isinstance(usage,dict) else {}}}
