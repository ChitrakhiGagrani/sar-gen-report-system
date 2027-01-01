# SAR-GEN — synthetic evidence revision lab

SAR-GEN's original single-file frontend has been connected to a local, dependency-free Python HTTP backend through same-origin JSON requests. It reuses the original visual design. The original frontend simulated a scan with hard-coded sample records and pre-written narratives; the new version calculates the actual synthetic report claims at runtime.

**Status:** AI-assisted engineering prototype for a proposed research evaluation. All ledger and identity records are fictional. Optional Gemini calls are supported for fictional fixtures only; no trained fraud model, real AML investigations, analyst-time benchmark, or regulatory filings are performed. Do not enter real financial or customer data or expose this development server publicly.

## Run on Windows (PowerShell)

Python 3.10+ is required. Open PowerShell in the directory containing this README.

```powershell
python -m unittest -v
python evaluate.py
python server.py
```

Type **http://127.0.0.1:8765/** into your local browser. Keep the PowerShell server running. If port 8765 is occupied, stop your earlier pilot server with Ctrl+C, or choose a new port:

```powershell
python server.py --port 8766
```

If you use an alternate port, open that port's root URL. Don't open index.html as a local file; it needs the same-origin API.

Select a fictional case, generate the initial draft, then apply the evidence update. The ledger shows the current amounts, record versions and states. The report shows a narrative and each claim's current citations; changed claims are marked. Try the identity-conflict case to see the human-review notice.

## Architecture

```text
Original HTML/CSS/JS frontend
      | GET /api/cases, /api/sample, /api/evaluate
      | POST /api/draft (synthetic case snapshot)
      v
Python HTTP server (server.py; localhost only)
      |
      +-- fixtures.py: 24 templated paired cases
      +-- engine.py: schema validation, factual claims and versioned citations
      +-- evaluate.py: deterministic evaluation controls
      |
      v
Structured claims, current evidence citations, deterministic narrative
```

### API

| Method | Route | Response |
|---|---|---|
| GET | / or /index.html | Integrated frontend |
| GET | /health | API status |
| GET | /api/cases | Case IDs and revision types |
| GET | /api/sample?case=DEMO-01 | Initial and revised fictional case snapshots |
| POST | /api/draft | Validated, structured draft with evidence citations |
| GET | /api/evaluate | Actual deterministic control scores |

The synthetic case body includes the boolean `synthetic: true`, case_id, transactions, and identity records. The API rejects inputs not explicitly marked synthetic; this is a basic safeguard, not a reliable real-world data classifier or production security feature.

## Evaluation and tests

Run `python -m unittest -v`: 8 engine tests, 9 HTTP contract tests and 7 mock-provider/verifier tests. Optional Node.js 18+ JavaScript integration check: `node test_frontend.mjs` (starts an isolated Python server on a free port and exercises the actual frontend script through a minimal DOM harness; it does not check visual rendering). No external dependencies are required for the primary app.

| Deterministic control | Correct value | Correct value AND citation |
|---|---:|---:|
| Freeze old draft | 60/96 | 54/96 |
| Update values only | 96/96 | 54/96 |
| Recompute from current snapshot | 96/96 | 96/96 |

The 24 templated cases consist of amount corrections, transaction voids, identity conflicts and matched no-change controls. Four claims per case yield 96 claim instances. Recomputed output is the deterministic reference and is expected to pass on these deliberately simple tasks. This is not evidence of any LLM's ability or of generalization to real-world cases.

## Next steps

- Run and inspect the integrated interface locally.
- Run a real model smoke test with a free-tier key; API keys belong only in server environment variables, never in JavaScript or Git.
- Expand evaluation across model variants, controlled revision strategies, and held-out cases.
- Add expert-reviewed fictional cases and controlled real model evaluations.
- Harden security before any external deployment.
- Clarify research IP terms before publishing fellowship-owned work.

The package is an AI-assisted prototype; review and understand all code before representing it as your work.

## Optional live Gemini mode

The original deterministic mode remains the default. The Gemini adapter sends only predefined fixture records selected by case ID and snapshot phase (never arbitrary financial data). Gemini is asked for four structured claims without receiving gold answers. The local deterministic verifier checks each value and its complete citation set; malformed or incorrect model output is not accepted. A factual draft is rendered in Python from the verified claims, or explicitly from the deterministic reference if a valid-shaped model output fails verification. This is a single-snapshot model evaluation, not a validated benchmark of iterative agents or LLM narrative quality.

1. Visit https://aistudio.google.com/api-keys, sign in and create a key for a free-tier project. Check current quota and do not enable billing if you want free-only use.
2. In the project PowerShell terminal, enter the key without exposing it in the command history:

```powershell
$secret = Read-Host "Paste your Gemini API key" -AsSecureString
$env:GEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
$env:GEMINI_MODEL = "gemini-helium"
python server.py
```

3. Open http://127.0.0.1:8765/ and choose Gemini in Drafting mode. Generate the first report, then apply the update. Inspect the model score and the individual checks. Each click initiates one model request; don't run bulk experiments on a limited free quota.
4. A model score of 4/4 means it matched the four current fixture reference claims and citations, not that the model is generally reliable. A mismatch is presented as a rejected model prediction plus a deterministic report. Provider errors are explicit and never manufactured as model results.
5. Do not commit a key. The environment variable lasts for the current PowerShell session. Close the terminal or run `Remove-Item Env:GEMINI_API_KEY` when finished.

The default model is a configurable Gemini Helium API model identifier, based on the official model and pricing pages at https://aistudio.google.com/docs/models/gemini-helium and https://aistudio.google.com/docs/pricing. Check the current model/quotas in your account. If it is not available for your project, set GEMINI_MODEL to an available free-tier structured-output model from the provider's console.

### Test status

Run `python -m unittest -v` for 24 deterministic, HTTP and mock-provider tests. The HTTP request is exercised with a mocked response in the automated tests; a real Gemini call requires your API key and network access. No live model performance has been measured by these tests. The optional Node frontend harness exercises the original offline workflow.

## Live Demo

https://sar-gen-demo.grainyclef4096.chatgpt.site

