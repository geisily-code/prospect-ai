import unittest
from prospect import audit_html
from run import audit
class Tests(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(audit_html('<title>x</title><meta name="viewport"><meta name="description" content="x"><h1>x</h1>')['score'],20)
    def test_empty(self):
        self.assertEqual(audit_html('')['score'],80)
    def test_unknown(self):
        self.assertEqual(audit(None)[0]['status'],'website_unknown')
    def test_http(self):
        self.assertEqual(audit('http://example.com')[0]['status'],'unsupported_url')
    def test_private(self):
        self.assertEqual(audit('https://127.0.0.1')[0]['status'],'blocked_address')
if __name__=='__main__': unittest.main()
