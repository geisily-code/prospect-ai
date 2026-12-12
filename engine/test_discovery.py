import unittest
from discovery import candidates

class DiscoveryTests(unittest.TestCase):
    def test_match(self):
        e={"type":"node","id":1,"tags":{"name":"Clínica Azul","website":"https://example.org"}}
        r=candidates("Clinica Azul",[e])
        self.assertEqual(r[0]["match"],"name_only")
        self.assertFalse(r[0]["verified"])
    def test_source(self):
        e={"type":"node","id":1,"tags":{"name":"Other","website":"https://example.org"}}
        self.assertEqual(candidates("Azul",[e],"https://www.openstreetmap.org/node/1")[0]["match"],"same_osm_record")
    def test_reject(self):
        for site in ["http://example.org","https://user@example.org","https://localhost","https://example.org:8080"]:
            self.assertEqual(candidates("Azul",[{"tags":{"name":"Azul","website":site}}]),[])
    def test_unrelated(self):
        self.assertEqual(candidates("Azul",[{"tags":{"name":"Verde","website":"https://example.org"}}]),[])
if __name__=="__main__":
    unittest.main()
