import io
import json
import unittest
from copy import deepcopy
from enterprise.fixtures import EVIDENCE, quality_cases
from enterprise.provider import complete
from enterprise.quality import assign_reviews, kappa, metrics, validate_answer


class QualityTests(unittest.TestCase):
    def test_fixture_detects_gate_limitation_instead_of_claiming_perfection(self):
        cases = quality_cases(); truth = [r["gold"] for r in cases]
        predicted = [validate_answer(r["response"], EVIDENCE)["accepted"] for r in cases]
        self.assertEqual(metrics(truth, predicted)["fp"], 3)
        self.assertEqual(metrics(truth, predicted)["tp"], 5)

    def test_fabricated_quote_rejected(self):
        self.assertEqual(validate_answer(quality_cases()[8]["response"], EVIDENCE)["reason"], "unverifiable_quote")

    def test_invalid_schema_and_empty_evidence(self):
        answer = deepcopy(quality_cases()[0]["response"])
        answer["citations"][0]["quote"] = ""
        self.assertFalse(validate_answer(answer, EVIDENCE)["accepted"])
        answer["confidence"] = True
        self.assertEqual(validate_answer(answer, EVIDENCE)["reason"], "schema")

    def test_perfect_quotes_do_not_prove_answer_semantics(self):
        self.assertTrue(validate_answer(quality_cases()[-1]["response"], EVIDENCE)["accepted"])
        self.assertFalse(quality_cases()[-1]["gold"])

    def test_known_confusion_matrix(self):
        m = metrics([True,True,False,False],[True,False,True,False])
        self.assertEqual((m["tp"],m["fp"],m["fn"],m["tn"]),(1,1,1,1))
        self.assertEqual(m["f1"],0.5)

    def test_kappa_known_agreement_and_undefined_constant(self):
        self.assertEqual(kappa([0,1,0,1],[0,1,0,1]),1)
        self.assertEqual(kappa([0,1,0,1],[1,0,1,0]),-1)
        self.assertIsNone(kappa([1,1],[1,1]))

    def test_reviewer_capacity_domain_and_conflict(self):
        tasks=[dict(id="A",domain="finance",priority=2,author="r1"),dict(id="B",domain="legal",priority=1)]
        reviewers=[dict(id="r1",domains=["finance"],available=True,capacity=2),dict(id="r2",domains=["finance"],available=True,capacity=1)]
        self.assertEqual(assign_reviews(tasks,reviewers),dict(assigned=[dict(task="A",reviewer="r2")],unassigned=["B"],loads=dict(r1=0,r2=1)))

    def test_mistral_http_contract_mocked_not_live_model_evaluation(self):
        def opener(req,timeout):
            self.assertEqual(req.full_url,"https://api.mistral.ai/v1/chat/completions")
            self.assertEqual(timeout,30)
            body=json.loads(req.data);self.assertEqual(body["model"],"explicit-model")
            self.assertEqual(body["response_format"],{"type":"json_object"})
            answer=quality_cases()[0]["response"]
            return io.BytesIO(json.dumps({"choices":[{"message":{"content":json.dumps(answer)}}]}).encode())
        result=complete("Question",EVIDENCE,api_key="fake-unit-test-key",model="explicit-model",opener=opener)
        self.assertTrue(validate_answer(result,EVIDENCE)["accepted"])


if __name__ == "__main__": unittest.main()
