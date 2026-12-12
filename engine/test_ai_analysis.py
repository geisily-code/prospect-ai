import unittest
from unittest.mock import patch, Mock
import ai_analysis as ai

class AnalysisTests(unittest.TestCase):
    def test_unknown_is_not_absence(self):
        facts=ai.evidence({"audit":{"status":"website_unknown"}})
        self.assertEqual(facts,{"website_known":False,"missing_checks":[]})
        with self.assertRaises(ValueError):
            ai.validate({"recommendation":"review"},facts)
    def test_only_verified_missing_checks(self):
        facts=ai.evidence({"website":"https://example.com","audit":{"status":"audited","checks":{"title":False,"h1":None}}})
        self.assertEqual(facts["missing_checks"],["title"])
        self.assertEqual(ai.validate({"recommendation":"review"},facts),"review")
    def test_extra_claim_rejected(self):
        with self.assertRaises(ValueError):
            ai.validate({"recommendation":"discovery","claim":"no website"},ai.evidence({}))
    @patch.dict("os.environ",{"GEMINI_API_KEY":"fake"})
    @patch("ai_analysis.urllib.request.urlopen")
    def test_quota_failure_prevents_request(self,request):
        reserve=Mock(side_effect=RuntimeError("quota"))
        with self.assertRaises(RuntimeError):
            ai.analyze({},reserve)
        request.assert_not_called()

if __name__=="__main__":
    unittest.main()
