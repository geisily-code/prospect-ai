import unittest
from unittest.mock import patch
import enrichment as e

class EnrichmentTests(unittest.TestCase):
    def test_cnpj(self):
        self.assertTrue(e.valid_cnpj("00.000.000/0001-91"))
        self.assertFalse(e.valid_cnpj("00.000.000/0001-92"))
        self.assertFalse(e.valid_cnpj("11111111111111"))
    @patch("enrichment.get_json")
    def test_invalid_never_calls_provider(self,fetch):
        with self.assertRaises(ValueError):
            e.company("123")
        fetch.assert_not_called()
    @patch("enrichment.get_json")
    def test_company_minimizes_data(self,fetch):
        fetch.return_value={"cnpj":"00000000000191","razao_social":"Example","qsa":[{"nome_socio":"Private"}]}
        result=e.company("00000000000191")
        self.assertFalse(result["match_verified"])
        self.assertNotIn("qsa",result)
    @patch("enrichment.get_json")
    def test_pagespeed_missing_key(self,fetch):
        with self.assertRaises(ValueError):
            e.pagespeed("https://example.com")
        fetch.assert_not_called()
    @patch("enrichment.get_json")
    def test_pagespeed_score(self,fetch):
        fetch.return_value={"lighthouseResult":{"categories":{"performance":{"score":0.75}}}}
        self.assertEqual(e.pagespeed("https://example.com","fake")["mobile_performance"],75)
