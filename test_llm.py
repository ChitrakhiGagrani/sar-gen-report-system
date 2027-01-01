import copy
import json
import os
import unittest
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError
import llm
from engine import summarize
from fixtures import cases

class LLMTests(unittest.TestCase):
    def setUp(self):
        self.task=next(cases())
        self.request={'case_id':'DEMO-01','phase':'final'}
        self.expected=summarize(self.task['final'])['claims']

    def test_allowlist_no_arbitrary_records(self):
        with self.assertRaises(ValueError):
            llm.built_in_snapshot({'case_id':'DEMO-01','phase':'final','transactions':[]})
        with self.assertRaises(ValueError):
            llm.built_in_snapshot({'case_id':'unknown','phase':'final'})

    def test_no_key_no_provider_call(self):
        with patch.dict(os.environ,{'GEMINI_API_KEY':''}):
            with patch('llm.urlopen') as network:
                with self.assertRaises(llm.ProviderError):
                    llm.llm_draft(self.request)
                network.assert_not_called()

    def test_correct_model_claims_accepted(self):
        with patch('llm.request_model',return_value=({'claims':self.expected},'fake-test-model',{})):
            out=llm.llm_draft(self.request)
        self.assertEqual(out['llm']['exact'],4)
        self.assertTrue(out['llm']['accepted'])
        self.assertEqual(out['llm']['source'],'verified_model_claims')

    def test_incorrect_models_rejected_and_labeled(self):
        candidate=copy.deepcopy(self.expected)
        candidate['total_amount_cents']['citations']=['tx-a@v1','tx-b@v1']
        candidate['largest_amount_cents']['value']=1
        with patch('llm.request_model',return_value=({'claims':candidate},'fake-test-model',{})):
            out=llm.llm_draft(self.request)
        self.assertEqual(out['llm']['exact'],2)
        self.assertFalse(out['llm']['accepted'])
        self.assertEqual(out['llm']['source'],'deterministic_fallback')
        self.assertEqual(out['claims'],self.expected)
        self.assertEqual(out['llm']['model_claims'],candidate)

    def test_malformed_model_result_rejected(self):
        with patch('llm.request_model',return_value=({'claims':{}},'fake-test-model',{})):
            with self.assertRaises(llm.ProviderError):
                llm.llm_draft(self.request)

    def test_mock_http_adapter_contract(self):
        body={'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':json.dumps({'claims':self.expected})}]}}], 'usageMetadata':{'totalTokenCount':300}}
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps(body).encode()
        with patch.dict(os.environ,{'GEMINI_API_KEY':'test-only-key','GEMINI_MODEL':'gemini-test'}):
            with patch('llm.urlopen',return_value=response) as network:
                result=llm.llm_draft(self.request)
        req=network.call_args.args[0]
        self.assertEqual(req.get_method(),'POST')
        self.assertTrue(req.full_url.endswith('gemini-test:generateContent'))
        self.assertNotIn('test-only-key',req.full_url)
        self.assertEqual(req.get_header('X-goog-api-key'),'test-only-key')
        payload=json.loads(req.data)
        self.assertIn('responseJsonSchema',payload['generationConfig'])
        self.assertNotIn('test-only-key',req.data.decode())
        self.assertEqual(result['llm']['usage']['totalTokenCount'],300)

    def test_rate_limit_is_explicit(self):
        with patch.dict(os.environ,{'GEMINI_API_KEY':'test-only-key','GEMINI_MODEL':'gemini-test'}):
            with patch('llm.urlopen',side_effect=HTTPError('https://example.invalid',429,'quota',{},None)):
                with self.assertRaisesRegex(llm.ProviderError,'quota'):
                    llm.llm_draft(self.request)
