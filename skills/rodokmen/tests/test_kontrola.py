import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import kontrola  # noqa: E402
from kontrola import kekule, research_log_stats  # noqa: E402


class KekuleTests(unittest.TestCase):
    P = {1: dict(n="Jan Novák"), 2: dict(n="Václav Novák"), 4: dict(n="Josef Novák"), 5: dict(n="Anna Malá")}

    def test_spravna_cisla_bez_upozorneni(self):
        P = dict(self.P)
        P[4] = dict(n="Josef Novák", note="otec Václava (2), syn Jana (8)")   # 8 v P není – nic
        P[5] = dict(n="Anna Malá", f=["matka Václava (2)", "* 1850 Holice čp. 12 (1850)"])
        self.assertEqual(kekule(P), [])

    def test_spatne_cislo_predka(self):
        P = dict(self.P)
        P[9] = dict(n="Josef Novák", note="otec Václava (2)")   # měl být 4
        P[2] = dict(n="Václav Novák", note="syn Anny Malé (5)")   # 5 je matka osoby 2? ne, 2 má rodiče 4 a 5 – sedí
        w = kekule(P)
        self.assertEqual(len(w), 1)
        self.assertIn("osoba 9", w[0])
        self.assertIn("dítě má mít číslo 4", w[0])

    def test_dite_s_jinym_cislem(self):
        P = dict(self.P)
        P[2] = dict(n="Václav Novák", note="syn Josefa Nováka (40)")
        P[40] = dict(n="Josef Novák")
        self.assertIn("rodiče mají čísla 4 a 5", kekule(P)[0])

    def test_jine_jmeno_nebo_opakovany_predek(self):
        P = dict(self.P)
        P[9] = dict(n="Josef Novák", note="otec Karla (2)")   # jiné jméno – číslo nejspíš něco jiného
        self.assertEqual(kekule(P), [])
        P[9] = dict(n="Josef Novák", note="otec Václava (2)")
        self.assertEqual(kekule(P, {4: 9}), [])   # osoba 9 je v rodokmenu i jako 4


class ResearchLogStatsTests(unittest.TestCase):
    def test_counts_numeric_and_text_identifiers(self):
        contents = "\n".join(
            (
                "| # | datum | zdroj |",
                "|---|---|---|",
                "| 1 | datum | zdroj |",
                "| BA-1 | datum | zdroj |",
                "| KA-1 | datum | zdroj |",
                "| STR-10 | datum | zdroj |",
            )
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "research_log.md"
            path.write_text(contents, encoding="utf-8")
            self.assertEqual(research_log_stats(str(path)), (4, []))

    def test_reports_duplicate_identifiers_case_insensitively(self):
        contents = "| BA-1 | a |\n| ba-1 | b |\n| 2 | c |\n| 2 | d |"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "research_log.md"
            path.write_text(contents, encoding="utf-8")
            self.assertEqual(research_log_stats(str(path)), (4, ["2", "BA-1"]))

    def test_missing_log_has_zero_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(research_log_stats(str(Path(tmp) / "missing.md")), (0, []))


class TextyProWeb(unittest.TestCase):
    """Nefunkční odkazy na osoby a sporné „žijící“ bez sestavení webu."""
    NS = dict(P={1: dict(n="Jan Novák", y="* 1975"), 2: dict(n="Václav Novák", y="1798–1860"), 4: dict(n="Josef Novák", y="1712 – ?")},
              RODINA={"anna": dict(n="Anna Malá", y="† 1879")}, SAME={},
              HYPOTEZY=[{"nadpis": "H", "text": "[X](/osoba/nikdo-neznamy/)", "polozky": []}])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        puvodni = kontrola.DATA
        self.addCleanup(setattr, kontrola, "DATA", puvodni)
        kontrola.DATA = self.tmp.name

    def pis(self, jmeno, text):
        p = Path(self.tmp.name) / jmeno
        p.parent.mkdir(exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def test_nefunkcni_odkazy(self):
        self.pis("zajimavosti.md", "[V](/osoba/vaclav-novak/) [J](/osoba/jan-novak-1975/) [A](/osoba/anna-mala-1879/#zapisy)\n"
                                   "<!-- [K](/osoba/v-komentari/) --> [V](/osoba/vaclav-novak/)")
        self.pis("pribehy/a.md", "[J](/osoba/josef-novak-1710/)")
        self.pis("pribeh.md", "[S](/osoba/stary-pribeh/)")   # web ho nečte, když je data/pribehy/
        self.pis("web.json", '{"uvod": "[V](/osoba/vaclav-novak-1798/)"}')
        self.pis("denik.jsonl", '{"nalez": "[A](/osoba/anna-mala/)"}\n')
        self.assertEqual(kontrola.nefunkcni_odkazy(self.NS), [
            "zajimavosti.md: /osoba/vaclav-novak/ → asi /osoba/vaclav-novak-1798/",
            "pribehy/a.md: /osoba/josef-novak-1710/ → asi /osoba/josef-novak-1712/",
            "denik.jsonl: /osoba/anna-mala/ → asi /osoba/anna-mala-1879/",
            "osoby.py (hypotézy): /osoba/nikdo-neznamy/"])

    def test_sporne_zijici(self):
        cizi = "Uvádí se i u žijících svědků."
        P = {1: dict(n="Jan", y="* 1975", note="Žijící – údaje jen základní."), 2: dict(n="Petr", note="Žijící"),   # v pořádku
             4: dict(n="Josef", y="1712 – ?", note=cizi),                                                          # web ho ukáže
             5: dict(n="Anna", note=cizi), 6: dict(n="Karel", y="1712–1770", note="Žijící příbuzná jména. Žijící.")}
        out = kontrola.sporne_zijici({"P": P})
        self.assertEqual([x.split(")")[0] for x in out], ["osoba 5 (Anna", "osoba 6 (Karel"])
        self.assertIn("žádný rok", out[0])
        self.assertIn("už nežije", out[1])


if __name__ == "__main__":
    unittest.main()
