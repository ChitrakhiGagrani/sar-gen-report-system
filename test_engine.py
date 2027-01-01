import unittest
from copy import deepcopy
from fixtures import cases
from engine import summarize,grade
from evaluate import evaluate
class EngineTests(unittest.TestCase):
    def test_all_gold_cases(self):
        for t in cases():
            with self.subTest(case=t["initial"]["case_id"]):
                self.assertEqual(summarize(t["initial"])["claims"],t["initial_gold"])
                self.assertEqual(summarize(t["final"])["claims"],t["final_gold"])
    def test_conflict_requires_review(self):
        t=list(cases())[2];r=summarize(t["final"])
        self.assertEqual(r["claims"]["identity_status"]["value"],"unresolved_conflict")
        self.assertIn("human review",r["narrative"])
    def test_nonsynthetic_rejected(self):
        t=next(cases())["initial"];t["synthetic"]=False
        with self.assertRaises(ValueError): summarize(t)
    def test_duplicate_transaction_rejected(self):
        t=next(cases())["initial"];t["transactions"].append(deepcopy(t["transactions"][0]))
        with self.assertRaises(ValueError): summarize(t)
    def test_negative_amount_rejected(self):
        t=next(cases())["initial"];t["transactions"][0]["amount_cents"]=-1
        with self.assertRaises(ValueError): summarize(t)
    def test_full_snapshot_passes_all(self):
        r=evaluate()["results"]["recompute_from_current_snapshot"];self.assertEqual(r["exact"],r["n_claims"])
    def test_value_only_has_provenance_errors(self):
        r=evaluate()["results"]["update_values_only"];self.assertLess(r["exact"],r["n_claims"]);self.assertGreater(r["stale_citations"],0)
    def test_frozen_draft_fails_changed_claims(self):
        r=evaluate()["results"]["freeze_old_draft"];self.assertEqual(r["changed_correct"],0)
if __name__=="__main__": unittest.main()
