"""prijmeni.py: příjmení ze jména, spojení mužského a ženského tvaru a data stránky /prijmeni/."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import prijmeni as pr  # noqa: E402


def osoba(jmeno, y="", sex="M", **k):
    return dict(dict(name=jmeno, y=y, sex=sex, st="doc", parents=[None, None]), **k)


def nazvy(*jmena, spojit=(), **otcove):
    """Skupiny tvarů pro osoby „Jan Hájek“ (žena podle -á)."""
    lide = {str(i): osoba(j, sex="F" if j.split()[-1].endswith("á") else "M", parents=[otcove.get(f"o{i}"), None]) for i, j in enumerate(jmena)}
    return sorted("/".join(x["tvary"]) for x in pr.prehled(lide, {}, spojit)["seznam"])


class Jmeno(unittest.TestCase):
    def test_prijmeni(self):
        for jmeno, zena, ceka in (
                ("Jan Novák", False, "Novák"), ("Václav Novák st.", False, "Novák"), ("Jan Novák (starší)", False, "Novák"),
                ("Marie Magdalena Nováková (?)", True, "Nováková"), ("Jan Novák z Holic", False, "Novák"),
                ("Anna Nováková, psaná též Malá", True, "Nováková"), ("Jan Adam", False, "Adam"), ("Anna Nová-Malá", True, "Nová-Malá"),
                ("Anna (příjmení neznámé)", True, None), ("Marie Magdalena (příjmení neznámé)", True, None),
                ("Anna Nováková (rodné příjmení neznámé)", True, None),      # příjmení po muži
                ("Anna Marie", True, None), ("Dorota", True, None), ("otec neuveden", False, None), ("N. N.", False, None), ("", False, None)):
            with self.subTest(jmeno=jmeno):
                self.assertEqual(pr.prijmeni(jmeno, zena), ceka)


class Spojeni(unittest.TestCase):
    def test_muzsky_a_zensky_tvar(self):
        for muz, zena in (("Novák", "Nováková"), ("Hájek", "Hájková"), ("Moravec", "Moravcová"), ("Havel", "Havlová"), ("Kouba", "Koubová"),
                          ("Novotný", "Novotná"), ("Krejčí", "Krejčová"), ("Žák", "Žáková"), ("Žáček", "Žáčková"), ("Zdeně", "Zdeňová"),
                          ("Bláha", "Blahová"), ("Hofmann", "Hofmanová"), ("Fiedler", "Fiedlerová")):
            with self.subTest(muz=muz):
                self.assertEqual(nazvy(f"Jan {muz}", f"Anna {zena}"), [f"{muz}/{zena}"])

    def test_podobna_zustanou_zvlast(self):
        self.assertEqual(nazvy("Jan Žák", "Jan Žáček", "Jan Kopecký", "Jan Kopečný", "Jan Adam", "Jan Adamec", "Jan Adámek", "Jan Paták", "Jan Pátek"),
                         ["Adam", "Adamec", "Adámek", "Kopecký", "Kopečný", "Paták", "Pátek", "Žák", "Žáček"])

    def test_nejednoznacny_zensky_tvar(self):
        self.assertEqual(nazvy("Jan Pešek", "Jan Peška", "Anna Pešková"), ["Pešek", "Peška", "Pešková"])
        self.assertEqual(nazvy("Jan Pešek", "Jan Peška", "Anna Pešková", o2="1"), ["Pešek", "Peška/Pešková"])   # rozhodne otec

    def test_rucni_spojeni(self):
        self.assertEqual(nazvy("Jan Kolář", "Petr Kolář", "Jan Kolár", "Anna Kolárová"), ["Kolár/Kolárová", "Kolář"])
        self.assertEqual(nazvy("Jan Kolář", "Petr Kolář", "Jan Kolár", "Anna Kolárová", spojit=[["Kolár", "Kolář"]]),
                         ["Kolár/Kolář/Kolárová"])


class Prehled(unittest.TestCase):
    def test_data(self):
        lide = {
            "a": osoba("Jan Novák", "* asi 1700 – † 1760", st="prob", zap=["Johann Nowak (?)", "Novak"]),
            "b": osoba("Petr Novák", "1730–1790", places=[dict(slug="lhota", name="Lhota")]),
            "c": osoba("Anna Nováková", "* 1800", "F", extra=True, places=[dict(slug="lhota", name="Lhota"), dict(slug="holice", name="Holice")]),
            "d": osoba("Eva Nováková", "* 1990", "F", extra=True, skryto=True, zap=["Tajná"]),
            "e": osoba("Jana Malá", "", "F"), "f": osoba("Marie (příjmení neznámé)", "* 1750", "F")}
        x = pr.prehled(lide, {"novakove": dict(k=8, slug="novakove", people=["a", "b"]), "mali": dict(k=9, slug="mali", people=["e"])})
        self.assertEqual(x["bez"], 1)
        novak, mala = x["seznam"]
        self.assertEqual(novak, dict(
            nazev="Novák", tvary=["Novák", "Nováková"], puvodni=["Nowak"], lide=["a", "b", "c", "d"], predku=2, od=1700, do=1990,
            mista=[dict(slug="lhota", name="Lhota", pocet=2), dict(slug="holice", name="Holice", pocet=1)], rody=["novakove"],
            nejstarsi="b"))   # doložený předek má přednost před starším pravděpodobným
        self.assertEqual((mala["nazev"], mala["od"], mala["nejstarsi"], mala["rody"]), ("Malá", None, None, ["mali"]))


if __name__ == "__main__":
    unittest.main()
