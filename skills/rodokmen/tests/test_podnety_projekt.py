"""Podněty z používání (11/2026): kontrola.py (dvojitý klíč, řádky deníku, „pomocník“ jako povolání), oprava.py (platný
výskyt klíče, poznámky SIDE, nové osoby v jedné dávce), brzda na Windows (os.replace), srozumitelné hlášky nástrojů.
Dočasný projekt se smyšlenými údaji, bez sítě."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))
import prohlizec  # noqa: E402
import slusne  # noqa: E402
import zaznamy_store  # noqa: E402

OSOBY = '''P = {
 1: dict(n="Jan Ukázka", y="* 1920", st="fam", f=["* 1920 Lhota"]),
 2: dict(n="Josef Ukázka", y="* 1890", st="fam", f=["* 1890 Lhota"]),
}
RODINA = {
 "anna-ukazka": dict(n="Anna Ukázka", y="* 1915", sex="F", otec=2, st="fam", f=["* 1915 Lhota"]),
 "anna-ukazka": dict(n="Anna Ukázka", y="* 1916", sex="F", otec=2, st="fam", f=["* 1916 Lhota"]),
}
'''


class Projekt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "p"
        r = novy_projekt(self.root)
        assert r.returncode == 0, r.stdout + r.stderr
        (self.root / "pracovni").mkdir(exist_ok=True)
        (self.root / "data" / "osoby.py").write_text(OSOBY, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def osoby(self):
        ns = {}
        exec((self.root / "data" / "osoby.py").read_text(encoding="utf-8"), ns)
        return ns

    def oprav(self, *zmeny):
        (self.root / "pracovni" / "o.json").write_text(
            json.dumps({"duvod": "x", "doklad": "y", "zmeny": list(zmeny)}, ensure_ascii=False), encoding="utf-8")
        return spust(self.root, "oprava.py", "pracovni/o.json", check=False)

    def test_dvojity_klic_je_chyba(self):
        r = spust(self.root, "kontrola.py", check=False)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("RODINA: klíč 'anna-ukazka' je v data/osoby.py 2×", r.stdout)

    def test_radky_deniku_z_jsonl(self):
        (self.root / "data" / "denik.jsonl").write_text('{"id": 1}\n{"id": 2}\n\n', encoding="utf-8")
        r = spust(self.root, "kontrola.py", check=False)
        self.assertIn("2 řádků deníku", r.stdout)

    def test_oprava_meni_platny_vyskyt(self):
        r = self.oprav({"soubor": "osoby", "skupina": "RODINA", "klic": "anna-ukazka", "fakta_pridej": ["švadlena"]})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.osoby()["RODINA"]["anna-ukazka"]["f"], ["* 1916 Lhota", "švadlena"])

    def test_side_nova_a_uprava(self):
        r = self.oprav({"soubor": "osoby", "skupina": "SIDE", "klic": "Marie Ukázka", "nove": True,
                        "pole": {"k": 2, "v": "sestra", "t": "Nejistý vztah."}})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.osoby()["SIDE"], [{"k": 2, "n": "Marie Ukázka", "v": "sestra", "t": "Nejistý vztah."}])
        r = self.oprav({"soubor": "osoby", "skupina": "SIDE", "klic": "Marie Ukázka", "pole": {"t": "Doložen jen křest."}})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([(s["t"], s["v"]) for s in self.osoby()["SIDE"]], [("Doložen jen křest.", "sestra")])
        r = self.oprav({"soubor": "osoby", "skupina": "SIDE", "klic": "Nikdo", "pole": {"t": "x"}})
        self.assertNotEqual(r.returncode, 0)

    def test_nove_osoby_v_jedne_davce(self):
        r = self.oprav({"soubor": "osoby", "skupina": "RODINA", "klic": "vaclav-ukazka", "nove": True,
                        "pole": {"n": "Václav Ukázka", "sex": "M", "otec": 2, "st": "fam"}},
                       {"soubor": "osoby", "skupina": "RODINA", "klic": "eva-ukazka", "nove": True,
                        "pole": {"n": "Eva Ukázka", "sex": "F", "otec": "vaclav-ukazka", "st": "fam"}})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(self.osoby()["RODINA"]["eva-ukazka"]["otec"], "vaclav-ukazka")

    def test_zapis_s_cestou_rekne_proc(self):
        r = spust(self.root, "zapis.py", "data/zaznamy.json", "k", "-", check=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("(tady „zaznamy“)", r.stderr)

    def test_napovedy(self):
        r = spust(self.root, "denik.py", "pridej", "--help", check=False)
        self.assertIn("nalezeno|vyvráceno", r.stdout + r.stderr)
        r = spust(self.root, "nalez.py", "--help", check=False)
        self.assertIn("role účastníka křtěnec", r.stdout)


class Pomocnik(unittest.TestCase):
    def hlasi(self, text):
        return any(n == "jméno agenta nebo modelu" for n, _ in zaznamy_store.zakazane_vzory(text))

    def test_povolani_neni_proces(self):
        for text in ("pomocník slévačský", "slévačský pomocník", "byl zednickým pomocníkem", "obchodní pomocník",
                     "pomocník u zedníka", "ano, kovářství, pomocník", "pomocník v kovárně", "Stellung: pomocník",
                     "pracoval jako pomocník", "zapsán jako pomocník", "Pomocník, bytem čp. 3", "pomocníci v domácnosti"):
            self.assertFalse(self.hlasi(text), text)

    def test_proces_se_hlasi(self):
        for text in ("Čte pomocník.", "ověření čtení pomocníka", "pomocník N3e", "Čteno pomocníkem, druhé čtení.",
                     "Pomocník zapsal zápis.", "Ověřil pomocník, úkol U-0013.", "Pomocník (sonnet): ARON", "pomocník přečetl rok",
                     "pomocníci prošli svazek", "nález pomocníka", "Pomocník: ARON, úmrtí 1880"):
            self.assertTrue(self.hlasi(text), text)


class Brzda(unittest.TestCase):
    def test_replace_se_opakuje(self):
        with tempfile.TemporaryDirectory() as d:
            cil = str(Path(d) / "stav.json")
            skutecny, pokusy = slusne.os.replace, []

            def obsazeno(a, b):
                pokusy.append(1)
                if len(pokusy) < 3:
                    raise PermissionError(5, "obsazeno")
                skutecny(a, b)

            with mock.patch.object(slusne.os, "replace", obsazeno):
                slusne._uloz(cil, {"a": 1})
            self.assertEqual((len(pokusy), json.loads(Path(cil).read_text(encoding="utf-8"))), (3, {"a": 1}))


class Prohlizec(unittest.TestCase):
    def test_chyba_playwrightu_jednou_vetou(self):
        def spadne(*_a, **_k):
            raise RuntimeError("Page.goto: net::ERR_ABORTED at https://example.org/\nCall log:\n  - navigating")

        err = io.StringIO()
        with mock.patch.object(prohlizec, "stav_nacti", lambda: {"port": 1, "host": "example.org"}), \
                mock.patch.object(prohlizec, "port_zije", lambda _p: True), \
                mock.patch.object(prohlizec, "playwright_je", lambda: True), \
                mock.patch.object(prohlizec, "pripoj", spadne), contextlib.redirect_stderr(err):
            kod = prohlizec.main(["klik", "text=x"])
        self.assertEqual(kod, 2)
        self.assertIn("ERR_ABORTED", err.getvalue())
        self.assertEqual(len(err.getvalue().strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
