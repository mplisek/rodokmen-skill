"""Konkrétní dům na mapě ("dum": true v mista.json, PR originálu #169): malá značka, ale pro domy a GEDCOM není obcí."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import novy_projekt, spust  # noqa: E402


class DumNaMape(unittest.TestCase):
    def test_dum_neni_obec(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            data = p / "web" / "src" / "data"

            def export():
                spust(p, "export_web.py")
                spust(p, "ged_export.py", "--bez-obrazku", "--prepsat")
                return ((data / "domy.json").read_text(encoding="utf-8"),
                        (p / "pracovni" / "rodokmen.ged").read_text(encoding="utf-8-sig"))
            pred = export()
            mista = p / "data" / "mista.json"
            m = json.loads(mista.read_text(encoding="utf-8"))
            m["Holice čp. 112"] = {"re": r"Holic\w* čp\. 112\b", "lat": 50.07, "lon": 15.99, "dum": True}
            mista.write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
            po = export()
            mesta = {x["name"]: x for x in json.loads((data / "site.json").read_text(encoding="utf-8"))["places"]}
            self.assertTrue(mesta["Holice čp. 112"]["house"])
            self.assertTrue(mesta["Holice čp. 112"]["lines"])
            self.assertFalse(mesta["Holice"]["house"])
            self.assertEqual(pred[0], po[0], "domy.json se kvůli domu na mapě změnilo")
            self.assertEqual(pred[1], po[1], "GEDCOM se kvůli domu na mapě změnil")


if __name__ == "__main__":
    unittest.main()
