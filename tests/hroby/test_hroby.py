"""Testy hroby.py (hřbitovní pasporty GisOnline): ženské tvary příjmení, hledání ve stažených hřbitovech
se spolupohřbenými, stažení projektu s podvrženým serverem. Bez internetu.

Z kořene repozitáře:
  python3 -I tests/hroby/test_hroby.py skills/rodokmen/tools
"""
import contextlib, io, json, os, shutil, sys, tempfile, types, unittest

TOOLS = os.path.abspath(sys.argv.pop(1) if len(sys.argv) > 1 else "skills/rodokmen/tools")
sys.path.insert(0, TOOLS)
import hroby  # noqa: E402

PROJEKT = {"title": "Lhota - hřbitov ", "alias": "lhota", "map": {"center": [-600000, -1100000]},
           "layers": {"items": [{"id": 10, "title": "Hroby", "public": True, "fidName": "fid",
                                 "attributes": [{"type": "children", "children": {"childId": 11}}]}]}}
HROBY = {"features": [{"properties": {"fid": 1, "cislo_hrob": "12", "typ_hrobu": {"value": "rodinný"}, "foto": [5]}},
                      {"properties": {"fid": 2, "cislo_hrob": "3", "typ_hrobu": None}}]}
ZEMRELI = {"features": [
    {"properties": {"parent_id": {"key": 1}, "prij_jmeno": "Nováková Marie", "narozeni": "9.8. 1901", "umrti": "17.1. 1982", "poradi": 2}},
    {"properties": {"parent_id": {"key": 1}, "prij_jmeno": "Novák František", "narozeni": "26.2. 1898", "umrti": "7.1. 1962", "poradi": 1}},
    {"properties": {"parent_id": {"key": 1}, "prij_jmeno": "Filková Věra", "narozeni": "8.5. 1927", "umrti": "8.5. 2010", "poradi": 3}},
    {"properties": {"parent_id": {"key": 2}, "prij_jmeno": "Dvořák Jan", "narozeni": "", "umrti": "1950", "poradi": 1}}]}


class KmenTest(unittest.TestCase):
    def test_zenske_tvary(self):
        self.assertEqual(hroby.kmen("Lisáková"), hroby.kmen("Lisák"))
        self.assertEqual(hroby.kmen("Norková"), hroby.kmen("Norek"))
        self.assertEqual(hroby.kmen("Novotná"), hroby.kmen("Novotný"))
        self.assertNotEqual(hroby.kmen("Novák"), hroby.kmen("Novotný"))


class ProjektTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.tmp, "data"))
        open(os.path.join(self.tmp, "data", "STAV.md"), "w").close()
        self.puvodni = (hroby.ROOT, hroby.SLOZKA, hroby.api, hroby.obec_v_bode)
        hroby.ROOT, hroby.SLOZKA = self.tmp, os.path.join(self.tmp, "pracovni", "hroby")
        hroby.api = lambda cesta: {"/api2/projects/7": PROJEKT, "/api2/layers/10": HROBY, "/api2/layers/11": ZEMRELI}[cesta]
        hroby.obec_v_bode = lambda x, y: {"obec": "Lhota", "okres": "Kolín"}

    def tearDown(self):
        hroby.ROOT, hroby.SLOZKA, hroby.api, hroby.obec_v_bode = self.puvodni
        shutil.rmtree(self.tmp)

    def vystup(self, f, **a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            f(types.SimpleNamespace(**a))
        return out.getvalue()

    def test_stahni_a_hledej(self):
        self.vystup(hroby.stahni, projekt=7, znovu=False)
        data = json.load(open(os.path.join(self.tmp, "pracovni", "hroby", "7.json"), encoding="utf-8"))
        self.assertEqual([h["cislo"] for h in data["hroby"]], ["3", "12"])   # číselné řazení
        self.assertEqual([o["jmeno"] for o in data["hroby"][1]["zemreli"]], ["Novák František", "Nováková Marie", "Filková Věra"])
        self.assertEqual(data["zdroj"]["obec"], "Lhota")
        with self.assertRaises(SystemExit):
            self.vystup(hroby.stahni, projekt=7, znovu=False)   # podruhé jen s --znovu
        out = self.vystup(hroby.hledej, prijmeni=["Nováková"], projekt=None)
        self.assertIn("2 zemřelých v 1 hrobech", out)
        self.assertIn("→ Novák František", out)
        self.assertIn("  Filková Věra", out)   # spolupohřbená bez značky
        self.assertNotIn("Dvořák", out)

    def test_hledej_bez_stazenych(self):
        with self.assertRaises(SystemExit):
            self.vystup(hroby.hledej, prijmeni=["Novák"], projekt=None)


if __name__ == "__main__":
    unittest.main()
