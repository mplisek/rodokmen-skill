"""co_najit.py: události předků bez zápisu, odhad rozmezí, obec, kniha a pořadí."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import co_najit as cn  # noqa: E402
from pomocne import novy_projekt  # noqa: E402

VZORY = cn.vzory_obci({"Lhota": {"re": "Lhot[aěuy]"}, "Dolany": {}, "Chyba": {"re": "("}})
ANO = dict(N="ano", O="ano", Z="ano")


POROVNEJ = '''import json, sys
sys.path.insert(0, "tools")
import co_najit as c
j = lambda n: json.load(open(n, encoding="utf-8"))
ns = {}
exec(open("data/osoby.py", encoding="utf-8").read(), ns)
lide, sv, v = j("web/src/data/site.json")["people"], j("data/svazky.json"), c.vzory_obci(j("data/mista.json"))
klic = lambda x, f: str([f(x["k"]), x["partner"] and f(x["partner"]), x["druh"], x["od"], x["do"], x["obec"], x["skupina"]])
a = {klic(x, lambda k: k) for x in c.seznam(c.z_projektu(ns, j("data/zaznamy.json"), sv), v, sv)}
b = {klic(x, lambda s: lide[s]["k"]) for x in c.seznam(c.z_webu(lide), v, sv)}
print("shoda" if a and a == b else sorted(a ^ b)[:10])
'''


def o(n, zena=False, doklady=None, f=(), y="", otec=None, matka=None, deti=(), predek=True, poradi=0):
    return dict(n=n, zena=zena, y=y, f=list(f), doklady=dict(ANO, **(doklady or {})), otec=otec, matka=matka, deti=list(deti), predek=predek, poradi=poradi)


def najdi(osoby, svazky=None):
    return {(x["k"], x["druh"]): x for x in cn.seznam(osoby, VZORY, svazky, letos=2026)}


class Obec(unittest.TestCase):
    def test_z_udaje(self):
        for f, druh, ceka in (("* 19. 1. 1861 Lhota č. 34, syn Jana z Dolan", "N", "Lhota"), ("* 1861, syn Jana z Dolan", "N", ""),
                              ("× 1792 Jan Novák", "O", ""), ("† 1800 Nová Ves č. 3", "Z", "Nová Ves"), ("koupil 1800 Dolany", "N", "")):
            with self.subTest(f=f):
                self.assertEqual(cn.obec([f], druh, VZORY), ceka)


class Seznam(unittest.TestCase):
    def test_zname_a_kniha(self):
        r = najdi({4: o("Jan Novák", doklady=dict(N="hledat"), f=["* 3. 4. 1850 Lhota č. 1"])},
                  {"a": dict(svazek="N Lhota 1840–1860", url="https://x"), "b": dict(svazek="N Lhota 1700–1900"), "c": dict(svazek="rejstřík N Lhota 1849–1851"),
                   "d": dict(svazek="O Lhota 1849–1851")})
        x = r[4, "N"]
        self.assertEqual((len(r), x["od"], x["do"], x["obec"], x["obec_asi"], x["skupina"], x["kniha"]["id"]), (1, 1850, 1850, "Lhota", False, 1, "a"))

    def test_odhad_podle_deti_a_svatby(self):
        r = najdi({4: o("Jan", doklady=dict(N="nezname", Z="nezname"), f=["× 1800 Lhota"], deti=[2]),
                   5: o("Anna", True, dict(N="nezname", Z="nezname"), deti=[2, "t"]),
                   2: o("Petr", f=["* 1802 Lhota"], otec=4, matka=5), "t": o("Eva", True, f=["* 1820 Lhota"], matka=5, predek=False)})
        self.assertEqual([r[4, "N"][x] for x in ("od", "do")], [1760, 1784])
        self.assertEqual([r[5, "N"][x] for x in ("od", "do", "obec", "obec_asi")], [1775, 1786, "Lhota", True])
        self.assertEqual((r[5, "N"]["skupina"], r[4, "N"]["skupina"]), (2, 3))
        self.assertEqual((r[4, "Z"]["od"], r[5, "Z"]["od"]), (1801, 1820))                       # otec mohl zemřít před narozením dítěte

    def test_zminka_v_datech(self):
        x = najdi({4: o("Jan", doklady=dict(N="nezname", Z="nezname"), y="doložen 1724–1728")})
        self.assertEqual((x[4, "N"]["do"], x[4, "Z"]["od"]), (1724, 1728))

    def test_svatba_jednou_za_par(self):
        lide = {4: o("Jan", doklady=dict(O="nezname"), f=["* 1770"], deti=[2]), 5: o("Anna", True, dict(O="nezname"), f=["* 1780 Dolany"], deti=[2]),
                2: o("Petr", f=["* 1802 Lhota"], otec=4, matka=5)}
        r = najdi(lide)
        self.assertEqual(list(r), [(4, "O")])
        self.assertEqual([r[4, "O"][x] for x in ("partner", "od", "do", "obec")], [5, 1796, 1803, "Dolany"])   # svatba bývá u nevěsty
        lide[5]["doklady"]["O"] = "ano"
        self.assertEqual(najdi(lide), {})

    def test_urad_a_poradi(self):
        r = cn.seznam({4: o("Jan", doklady=dict(Z="pozadat"), f=["† 1970 Lhota"], poradi=4), 8: o("Petr", doklady=dict(N="nezname"), poradi=8),
                       16: o("Karel", doklady=dict(N="hledat"), f=["* 1850 Lhota"], poradi=16)}, VZORY, letos=2026)
        self.assertEqual([(x["k"], x["skupina"], x["urad"]) for x in r], [(16, 1, False), (8, 3, False), (4, 4, True)])
        self.assertEqual(cn.roky_text(r[1]), "rok neznáme")

    def test_kdo_v_seznamu_neni(self):
        zijici = o("Žijící", doklady=dict(N="hledat"), f=["* 1980 Lhota"])
        del zijici["doklady"]["Z"]
        self.assertEqual(najdi({2: zijici, 4: dict(o("Skrytý"), doklady=None), 6: o("Hotový"), 8: o("Kniha shořela", doklady=dict(N="neni")),
                                "s": o("Sestra", True, dict(N="hledat"), predek=False)}), {})


class Projekt(unittest.TestCase):
    def test_ukazka(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "ukazka"
            r = novy_projekt(p, "--ukazka")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            pust = lambda *a: subprocess.run([sys.executable, "-I", "-X", "utf8", str(p / "tools" / "co_najit.py"), *a], capture_output=True, text=True, encoding="utf-8")   # noqa: E731
            r = pust()
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            self.assertIn("== Známe rok i obec:", r.stdout)
            self.assertIn("(vypíše --vse)", r.stdout)
            self.assertNotIn("(1)", r.stdout)
            self.assertIn("nic nechybí", pust("999999").stdout)
            # výpis v terminálu a data stránky musí vyjít stejně
            (p / "porovnej.py").write_text(POROVNEJ, encoding="utf-8")
            e = subprocess.run([sys.executable, "-I", "-X", "utf8", str(p / "tools" / "export_web.py")], cwd=p, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(e.returncode, 0, e.stdout + e.stderr)
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(p / "porovnej.py")], cwd=p, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual((r.stdout.strip(), r.stderr), ("shoda", ""))


if __name__ == "__main__":
    unittest.main()
