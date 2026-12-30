"""vzorce.py: řady přes generace a kontrola výběru; export_web.py: výběr zajímavostí po tématech a místní události. Vymyšlené osoby."""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import export_web  # noqa: E402
import vzorce as v  # noqa: E402


def o(n, *f, **k):
    return dict(n=n, f=list(f), st="doc", **k)


P = {1: o("Jan Malý", "* 1. 1. 1900 Lhota"),
     2: o("Josef Malý", "* 1. 3. 1870 Lhota", "× 1. 9. 1899 Lhota, Eva Bílá", "povolání: kovář (1899)"),
     3: o("Eva Bílá", "* 5. 5. 1875 Ves", "† 2. 2. 1910 Lhota, příčina: souchotiny"),
     4: o("Karel Malý", "* 1. 1. 1840 Lhota", "× 1. 1. 1870 Lhota, Anna Nová", "† 1. 1. 1880 Lhota", "kovář"),
     5: o("Anna Nová", "* 1. 1. 1845 Ves", "× 1. 1. 1870 Lhota, Karel Malý", "× 1. 1. 1882 Lhota, Petr Starý"),
     8: o("Václav Malý", "* 1. 1. 1800 Lhota", "kovář ve Lhotě"),
     6: o("Jiří Bílý", "* 1. 1. 1850 Ves", "syn kováře Jiřího", "× 1. 1. 1874 Ves, Marie Horová"),
     7: o("Marie Horová", "* 1. 1. 1855 Ves", "nemanželská dcera Rozálie Horové")}
SIDE = [{"k": 3, "n": "Emil Bílý", "r": ["krest_emil"], "t": "Starší bratr Evy, * 9. února 1874 Ves."},
        {"k": 3, "n": "Ota Bílý", "t": "Nevlastní bratr, * 1. 1. 1860."},
        {"k": 1, "n": "dítě", "t": "Bratr Jana, mrtvě narozen 1. 1. 1906."}, {"k": 3, "n": "hoch", "t": "Bratr Evy, mrtvě narozen 1. 1. 1880."}]


class Vzorce(unittest.TestCase):
    def setUp(self):
        self.r = v.Rodina(P, {}, SIDE)
        self.v = {n: (f, e, p) for n, f, e, p in v.vzorce(self.r)}

    def test_rada_pres_generace(self):
        f, _, p = self.v["Dítě před svatbou, na cestě při svatbě nebo bez zapsaného otce"]
        self.assertEqual(set(f), {1, 2, 3, 7})
        self.assertIn("Emil Bílý 39 dní po", f[3])   # první dítě i ze sourozenců, ne z nevlastních
        self.assertEqual(v.rady(self.r, f, p)[0], [7, 3, 1])
        f, _, p = self.v["Řemeslo a stav: kovář"]
        self.assertEqual(v.rady(self.r, f, p), [[8, 4, 2]])   # syn kováře není kovář

    def test_ztrata_rodice_a_mrtve_deti(self):
        f = self.v["Dítě, které brzy ztratilo rodiče (do 15 let)"][0]
        self.assertIn("matku v 10", f[1])
        self.assertIn("ztratil otce v 9", f[2])
        self.assertEqual(set(self.v["Mrtvě narozené děti"][0]), {1, 3})

    def test_nahoda(self):
        self.assertEqual(v.sila(self.r, {1: "", 2: ""}, {1, 2, 3, 4}, "oba"), (1, None))   # málo údajů: nelze posoudit
        muzi = {2 ** i: o(f"Muž {i}", f"* 1. 1. {1900 - 5 * i} Lhota") for i in range(12)}
        je, nahoda = v.sila(v.Rodina(muzi), {k: "" for k in list(muzi)[:6]}, set(muzi), "oba")
        self.assertEqual(je, 5)
        self.assertTrue(1.5 < nahoda < 5, nahoda)

    def test_svatba_zapsana_dvakrat(self):
        self.assertEqual([v.svateb(o("A", "× 1. 1. 1800 Ves, Eva", "× Eva")), v.svateb(P[5])], [1, 2])

    def test_vypis(self):
        for data in (P, {1: o("Jan Malý")}):
            ven = io.StringIO()
            with contextlib.redirect_stdout(ven):
                v.vypis(v.Rodina(data, {}, SIDE if data is P else []))
            self.assertIn("RODOVÉ VZORCE" if data is P else "Žádný vzorec", ven.getvalue())


class Vyber(unittest.TestCase):
    DETI = {"a": ["b"], "b": ["c"], "c": []}

    def k(self, rada, tema=v.VZORCE, text="Text."):
        return v.kontrola([("X", tema, text, rada)], self.DETI)

    def test_oddily(self):
        z = v.oddily("# Z\n<!-- x -->\n## A\nRod: [M](/rod/m/)\nTéma: Vzorce v rodině\nŘada: a | x; b\nText.\n## B\nTéma:\nNic.")
        self.assertEqual(z, [("A", v.VZORCE, "Text.", "a | x; b"), ("B", "", "Nic.", "")])
        self.assertEqual(v.lide_rady("a | x; b; "), [("a", "x"), ("b", "")])

    def test_rodovy_vzorec_je_jedna_linie(self):
        self.assertEqual(self.k("a | x; b | y; c | z") + self.k("a | třikrát") + self.k("a; c", v.OSUDY), [])
        for rada in ("a; b", "a; c; b", ""):
            self.assertIn("není rodový vzorec", self.k(rada)[0], rada)
        self.assertIn("neznámá osoba x", self.k("x")[0])

    def test_delka_a_pocet(self):
        self.assertIn("má 50 slov", self.k("a", "Jména", "slovo " * 50)[0])
        self.assertEqual(self.k("a", text="slovo " * 50), [])
        self.assertIn("žádná nemá řádek", v.kontrola([("X", "", "t", "")] * 31)[0])
        self.assertIn("nejvýš 30", v.kontrola([("X", "Jména", "t", "")] * 31)[0])


class Export(unittest.TestCase):
    def test_bez_temat_beze_zmeny(self):
        self.assertEqual(export_web.vyber_zajimavosti([("", "a\n"), ("", "b\n")]), "a\nb\n")

    def test_poradi_temat_a_zbytek(self):
        t = export_web.vyber_zajimavosti([("Jména", "[1]"), ("", "[2]"), (v.OSUDY, "[3]"), (v.VZORCE, "[4]"), ("Jména", "[5]")])
        poradi = [t.index(x) for x in (v.VZORCE, "[4]", v.OSUDY, "[3]", "Jména", "[1]", "[5]", "Další drobnosti (1)", "[2]")]
        self.assertEqual(poradi, sorted(poradi))
        self.assertNotIn("Další drobnosti", export_web.vyber_zajimavosti([("Jména", "x")]))

    def test_mistni_udalosti(self):
        dobra = dict(rok=1842, text="Požár", obce=["Lhota", "Ves"], zdroj="Kronika")
        with contextlib.redirect_stdout(io.StringIO()) as ven:
            u = export_web.udalosti_mist([dobra, dict(dobra, zdroj=""), dict(dobra, rok="1842"), "x", dict(dobra, obce=["Cizí"])], {"Lhota"})
        self.assertEqual(u, [dict(rok=1842, text="Požár", obce=["Lhota"], zdroj=dict(nazev="Kronika"))])   # obec, kterou přístup nemá, se nevypíše
        self.assertEqual(ven.getvalue().count("POZOR"), 3)


if __name__ == "__main__":
    unittest.main()
