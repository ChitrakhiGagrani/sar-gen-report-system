"""End-to-end HTTP contract tests; server binds to a free local port."""
import json
import threading
import unittest
from unittest.mock import patch
from engine import summarize
from fixtures import cases
from http.server import ThreadingHTTPServer
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from server import Handler

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.httpd.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)

    def get(self, path):
        with urlopen(self.url + path, timeout=3) as response:
            return json.load(response)

    def draft(self, case):
        req = Request(self.url + "/api/draft", data=json.dumps(case).encode(), headers={"Content-Type":"application/json"})
        with urlopen(req, timeout=3) as response:
            return json.load(response)

    def test_home_and_index(self):
        for path in ("/", "/index.html", "/?cache=1"):
            with urlopen(self.url + path, timeout=3) as res:
                self.assertEqual(res.status, 200)
                body = res.read().decode()
                self.assertIn("SAR-GEN", body)
                self.assertIn("/api/draft", body)
                self.assertIn("applyRevision", body)

    def test_health(self):
        self.assertEqual(self.get("/health")["status"], "ok")

    def test_catalog_and_revision(self):
        catalog = self.get("/api/cases")["cases"]
        self.assertEqual(len(catalog), 24)
        task = self.get("/api/sample?case=DEMO-01")
        initial = self.draft(task["initial"])
        revised = self.draft(task["final"])
        self.assertEqual(initial["claims"]["total_amount_cents"]["value"], 40000)
        self.assertEqual(revised["claims"]["total_amount_cents"]["value"], 47000)
        self.assertIn("tx-b@v2", revised["claims"]["total_amount_cents"]["citations"])
        self.assertNotIn("tx-b@v1", revised["claims"]["total_amount_cents"]["citations"])

    def test_conflict(self):
        task = self.get("/api/sample?case=DEMO-03")
        report = self.draft(task["final"])
        self.assertEqual(report["claims"]["identity_status"]["value"], "unresolved_conflict")
        self.assertIn("human review", report["narrative"])

    def test_reject_unknown_and_nonsynthetic(self):
        with self.assertRaises(HTTPError) as error:
            self.get("/api/sample?case=unknown")
        self.assertEqual(error.exception.code, 404)
        with self.assertRaises(HTTPError) as error:
            self.draft({"synthetic":False})
        self.assertEqual(error.exception.code, 400)

    def test_llm_status_no_secret(self):
        with patch.dict("os.environ", {"GEMINI_API_KEY":"never-return-this-key"}):
            config = self.get("/api/llm-status")
        self.assertTrue(config["configured"])
        self.assertNotIn("never-return-this-key",json.dumps(config))

    def test_llm_endpoint_mocked_provider(self):
        task = next(cases())
        expected = summarize(task["final"])["claims"]
        req = Request(self.url + "/api/llm-draft",data=json.dumps({"case_id":"DEMO-01","phase":"final"}).encode(),headers={"Content-Type":"application/json"})
        with patch("llm.request_model",return_value=({"claims":expected},"mock-http-model",{})):
            with urlopen(req,timeout=3) as res:
                report=json.load(res)
        self.assertEqual(report["llm"]["exact"],4)
        self.assertTrue(report["llm"]["accepted"])

    def test_llm_endpoint_rejects_arbitrary_input(self):
        req = Request(self.url + "/api/llm-draft",data=json.dumps({"case_id":"DEMO-01","phase":"final","transactions":[]}).encode(),headers={"Content-Type":"application/json"})
        with self.assertRaises(HTTPError) as error:
            urlopen(req,timeout=3)
        self.assertEqual(error.exception.code,400)

    def test_live_evaluation(self):
        results = self.get("/api/evaluate")["results"]
        self.assertEqual(results["update_values_only"]["exact"],54)
        self.assertEqual(results["recompute_from_current_snapshot"]["exact"],96)

if __name__ == "__main__":
    unittest.main()
