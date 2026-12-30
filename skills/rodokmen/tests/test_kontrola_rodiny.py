"""kontrola_rodiny.py: jiná matka ve křtu, nezaložení rodiče a obce daleko od rodiny (jen vymyšlená jména)."""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import kontrola_rodiny as kr  # noqa: E402


def zapis(klic, druh, datum, nazev, shrnuti="", **k):
    return dict(klic=klic, druh=druh, datum=datum, nazev=nazev, shrnuti=shrnuti, **k)


def neznamy(p):
    return p.get("n", "") in ("", "?")


def rodina(P, zaz, prep=None, **ns):
    return kr.Rodina(dict(P=P, **ns), zaz, prep or {})


class Text(unittest.TestCase):
    def test_rodice_v_textu(self):
        for text, zena, jmeno, ceka in (
                ("Jan, syn sedláka Václava Nováka z Lhoty a jeho ženy Anny roz. Malé.", False, "Jan", ("Václava Nováka", "Anny")),
                ("Anna, dcera Františka Nováka a Kateřiny, dcery Petra Malého", True, "Anna", ("Františka Nováka", "Kateřiny")),
                ("dcera Antonína Nováka a Antonie Malé", True, "Marie", ("Antonína Nováka", "Antonie Malé")),
                ("syn svobodné Anny Novákové", False, "Jan", (None, "Anny Novákové")),
                ("Křest: dcera Marie Jana Nováka a Anny", True, "Marie", (None, None)),            # jméno dítěte, ne rodiče
                ("syn Jana Nováka, kmotr Petr Malý a Dorota Tichá", False, "Jan", ("Jana Nováka", None)),
                ("syn Jana Nováka a Petra Malého", False, "Karel", ("Jana Nováka", None)),
                ("Křtěnec Jan, matka Rosina, otec neuveden", False, "Jan", (None, "Rosina")),
                ("Jan Novák, syn † Jiřího Nováka, a Anna, dcera Marka Malého", False, "Jan", ("Jiřího Nováka", None)),   # nevěsta
                ("Jan Novák, syn Jiřího Nováka, a Marie, dcera Marka Malého", False, "Jan", ("Jiřího Nováka", None)),
                ("Jan Novák, syn Jiřího Nováka, a Anna, dcera Marka Malého", True, "Anna", ("Marka Malého", None)),
                ("syn Jana Nováka a Marie Malé", False, "Petr", ("Jana Nováka", "Marie Malé")),
                ("Jan, syn Josefa a Marie.", False, "Jan", ("Josefa", "Marie")),
                ("syn Josef * 1792", False, "Jan", (None, None)), ("dcera Marie * 1790", True, "Anna", (None, None)),   # vlastní děti
                ("Křest Jana Nováka", False, "Jan", (None, None)), ("", True, "", (None, None))):
            with self.subTest(text=text):
                self.assertEqual(kr.rodice_v_textu(text, zena, jmeno), ceka)

    def test_stejna_zena(self):
        for a, b, ceka in (("Kateřina Malá", "Catharinae", True), ("Marie Magdalena Malá", "Majdaleny", True), ("Alžběta Malá (?)", "Elisabeth", True),
                           ("Kateřina Malá", "Anny Malé", False), ("Dorota (příjmení neznámé)", "Rozálie", False), ("matka neuvedena", "Anna", True),
                           ("Anna Marie Malá", "Marie", True)):
            with self.subTest(a=a, b=b):
                self.assertEqual(kr.stejna_zena(a, b), ceka)


class Matka(unittest.TestCase):
    P = {1: dict(n="Jan Novák", y="1750–1800", r=["krest_jan"]), 2: dict(n="Václav Novák"), 3: dict(n="Kateřina Malá")}

    def test_z_textu_a_prekladu(self):
        z = zapis("krest_jan", "N", "3. 4. 1750", "Křest – Jan Novák", "Jan, syn Václava Nováka a Anny.")
        self.assertEqual(kr.jina_matka(rodina(self.P, [z])), [(1, "krest_jan", "Kateřina Malá", "Anny")])
        self.assertEqual(kr.jina_matka(rodina(self.P, [dict(z, shrnuti="Křest ve Lhotě")], {"krest_jan": dict(cs="syn Václava a Anny")}))[0][3], "Anny")
        self.assertEqual(kr.jina_matka(rodina(self.P, [dict(z, shrnuti="syn Václava Nováka a Kateřiny")])), [])
        self.assertEqual(kr.jina_matka(rodina(self.P, [dict(z, shrnuti="syn Václava Nováka")])), [])          # matku nejmenuje
        self.assertEqual(kr.jina_matka(rodina(self.P, [dict(z, datum="1780")])), [])                         # křest jeho syna Jana
        P = {**self.P, 1: dict(self.P[1], overeno={"matka-ve-krtu": "druhé jméno"})}
        self.assertEqual(kr.jina_matka(rodina(P, [z])), [])

    def test_bez_roku_narozeni(self):
        P = {2: dict(n="Jan Novák", r=["k"]), 5: dict(n="Kateřina Malá")}
        z = zapis("k", "N", "1771", "Křest – Jan Novák", "Jan, syn Josefa Nováka a Anny.")
        self.assertEqual(len(kr.jina_matka(rodina(P, [z]))), 1)
        self.assertEqual(kr.jina_matka(rodina({**P, 3: dict(n="Anna", r=["k"])}, [z])), [])        # křest jeho syna Jana cituje i manželka
        self.assertEqual(kr.jina_matka(rodina(P, [dict(z, nazev="Křest – Jan Dvořák")])), [])
        self.assertEqual(kr.jina_matka(rodina(P, [dict(z, nazev="Křest – Matěj Novák")])), [])

    def test_z_ucastniku(self):
        ucast = [dict(osoba="1", role="křtěnec"), dict(jmeno="Anna Tichá", role="matka")]
        z = zapis("krest_jan", "N", "1750", "Křest", ucastnici=ucast)
        self.assertEqual(kr.jina_matka(rodina(self.P, [z]))[0][3], "Anna Tichá")
        z["ucastnici"] = [ucast[0], dict(osoba="3", role="matka")]
        self.assertEqual(kr.jina_matka(rodina(self.P, [z])), [])
        z["ucastnici"] = [dict(osoba="2", role="křtěnec"), ucast[1]]   # Jan je v zápisu jen zmíněný
        self.assertEqual(kr.jina_matka(rodina(self.P, [z])), [])

    def test_pribuzny_mimo_primou_linii(self):
        R = {"eva": dict(n="Eva Nováková", sex="F", y="* 1755", otec=2, matka=3, r=["krest_eva"])}
        z = zapis("krest_eva", "N", "1755", "Křest – Eva Nováková", "Eva, dcera Václava Nováka a Doroty")
        self.assertEqual(kr.jina_matka(rodina(self.P, [z], RODINA=R))[0][:2], ("eva", "krest_eva"))


class Nezalozeni(unittest.TestCase):
    def test_udaj_zapis_a_same(self):
        P = {1: dict(n="Jan Novák"), 2: dict(n="Václav Novák", f=["syn mlynáře Petra Nováka a Doroty"]), 3: dict(n="Anna Malá", y="1760–1820", r=["umrti_anna"]),
             4: dict(n="Petr Novák")}
        z = zapis("umrti_anna", "Z", "1820", "Úmrtí – Anna Nováková", "Anna, dcera Karla Malého, 60 let")
        self.assertEqual(kr.nezalozeni(rodina(P, [z]), neznamy),
                         [(2, "matka", "Doroty", "údaj"), (3, "otec", "Karla Malého", "umrti_anna")])
        self.assertEqual(kr.nezalozeni(rodina({**P, 5: dict(n="Dorota"), 12: dict(n="Karel Malý")}, [z], SAME={6: 12}), neznamy), [])
        P[2]["overeno"], P[3]["overeno"] = {"nezalozeni-rodice": "jen kandidát"}, {"nezalozeni-rodice": "sporné"}
        self.assertEqual(kr.nezalozeni(rodina(P, [z]), neznamy), [])

    def test_svatba_bez_data_u_osoby(self):
        z = zapis("s", "O", "1795", "Sňatek – Jan Novák a Anna Malá", "Jan Novák, syn † Jiřího Nováka, a Anna, dcera Marka Malého.")
        P = {1: dict(n="Petr Novák"), 2: dict(n="Jan Novák", r=["s"]), 3: dict(n="Anna Malá", r=["s"])}
        self.assertEqual(kr.nezalozeni(rodina(P, [z]), neznamy), [(2, "otec", "Jiřího Nováka", "s"), (3, "otec", "Marka Malého", "s")])
        z["ucastnici"] = [dict(osoba="2", role="ženich"), dict(osoba="3", role="nevěsta")]
        self.assertEqual(len(kr.nezalozeni(rodina(P, [z]), neznamy)), 2)

    def test_dite_stejneho_jmena(self):
        P = {1: dict(n="Jan Novák", y="1760–1820", r=["umrti_ditete"])}
        z = zapis("umrti_ditete", "Z", "1790", "Úmrtí – Jan Novák", "Jan, syn Jana Nováka")
        self.assertEqual(kr.nezalozeni(rodina(P, [z]), neznamy), [])


class Obce(unittest.TestCase):
    def test_vzdalene(self):
        bod = {"Lhota": (50, 15), "Dolany": (50, 15.1), "Kamenice": (50, 17)}
        km = lambda a, b: 70 * math.dist(a, b)   # noqa: E731
        P = dict.fromkeys(range(1, 40), {})
        obce = {4: {"Kamenice"}, 8: {"Lhota", "Kamenice"}, 9: {"Dolany"}, 16: {"Kamenice"}, 18: {"Dolany", "Kamenice"}, 30: {"Kamenice"}}
        # 8 má Kamenici společnou s dítětem 4 i otcem 16, 30 nemá v rodině s čím porovnat
        self.assertEqual(kr.vzdalene_obce(P, {}, obce, bod, km), {"Kamenice": [(18, 133)]})


if __name__ == "__main__":
    unittest.main()
