"""Adresa osoby po doplnění roku přejde na jmenovce: export_web.py upozorní na odkaz v textu, který tiše vede na jiného
člověka, a upozorňuje, dokud ho někdo neopraví."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))
import export_web  # noqa: E402

JMENA = {"4": "Jan Novák", "6": "Jan Novák"}
PRED = {"4": "jan-novak", "6": "jan-novak-6"}
PO = {"4": "jan-novak-1820", "6": "jan-novak"}
ODKAZ = {"pribeh.md": "Viz [Jan](/osoba/jan-novak/)."}


class PresunuteAdresy(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.soubor = str(Path(self.tmp.name) / "pracovni" / "a.json")

    def beh(self, texty, adresy, jmena=JMENA):
        return export_web.presunute_adresy(texty, adresy, jmena, self.soubor)

    def test_hlasi_se_dokud_se_neopravi(self):
        cekam = [("pribeh.md", "jan-novak", "4", "6", "jan-novak-1820")]
        self.assertEqual(self.beh(ODKAZ, PRED), [])
        self.assertEqual(self.beh(ODKAZ, PO), cekam)
        self.assertEqual(self.beh(ODKAZ, PO), cekam)
        self.assertEqual(self.beh({"pribeh.md": "/osoba/jan-novak-1820/"}, PO), [])
        self.assertEqual(self.beh(ODKAZ, PO), [])   # nový odkaz po opravě míří na nového majitele záměrně

    def test_adresa_chvili_volna(self):
        self.beh(ODKAZ, PRED)
        self.assertEqual(self.beh(ODKAZ, {"4": "jan-novak-1820", "6": "jan-novak-6"}), [])   # nefunkční odkaz hlásí export zvlášť
        self.assertEqual(len(self.beh(ODKAZ, PO)), 1)

    def test_precislovana_osoba_se_nehlasi(self):
        self.beh(ODKAZ, {"4": "jan-novak"}, {"4": "Jan Novák"})
        self.assertEqual(self.beh(ODKAZ, {"4": "petr-maly", "8": "jan-novak"}, {"4": "Petr Malý", "8": "Jan Novák"}), [])

    def test_export_projektu(self):
        p = Path(self.tmp.name) / "projekt"
        self.assertEqual(novy_projekt(p).returncode, 0)
        osoby = p / "data" / "osoby.py"
        zdroj = ('P = {{1: dict(n="Eva Nová", y="* 1900", st="doc", f=[]), 2: dict(n="Jan Nový", y="{}", st="doc", f=[]),\n'
                 '     4: dict(n="Jan Nový", y="", st="doc", f=[])}}\nSAME = {{}}\nSIDE = []\nLINES = {{}}\nISSUES = {{}}\n')
        osoby.write_text(zdroj.format(""), encoding="utf-8")
        (p / "data" / "zajimavosti.md").write_text("## Mlynář\n\nViz [Jan](/osoba/jan-novy/).\n", encoding="utf-8")
        self.assertNotIn("dřív vedl", spust(p, "export_web.py").stdout)
        osoby.write_text(zdroj.format("* 1870"), encoding="utf-8")
        for _ in range(2):
            r = spust(p, "export_web.py").stdout
            self.assertIn("odkaz /osoba/jan-novy/ v zajimavosti.md dřív vedl na osobu 2", r)
            self.assertIn("oprav ho na /osoba/jan-novy-1870/", r)
        self.assertIn("jan-novy", json.loads((p / "pracovni" / ".adresy_osob.json").read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
