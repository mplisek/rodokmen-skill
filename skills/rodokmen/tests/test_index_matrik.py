"""index_matrik.py: výběr obce, hledání jména a výpis (bez sítě, index je podvržený)."""
import contextlib
import io
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import index_matrik as im  # noqa: E402

OBCE = {"lhota": dict(nazvy=["Lhota"], zapisu=2), "lhota-kladno": dict(okres="Kladno", nazvy=["Lhota"], zapisu=1), "lhota-u-lesa": dict(nazvy=["Lhota u Lesa"], zapisu=1),
        "oselce": dict(nazvy=["Oselce", "Weselcz (Oselce)"], zapisu=1), "dolany": dict(nazvy=["Dolany"], zapisu=1)}
SOUBORY = {"obce.json": OBCE,
           "obce/lhota.json": dict(obec="lhota", knihy={"a/1": dict(nazev="Lhota N", farnost="Lhota", roky="1780-1800", url="https://x/1"), "a/2": dict(nazev="Lhota Z")},
                                   precteno=[dict(kniha="a/1", snimek="12", datum="1790-01-02", typ="N", obec="Lhota 3", osoby="dítě: Jan; otec: Josef Nowak", cetl="čtenář", jistota="vysoká"),
                                             dict(kniha="a/2", snimek="5", datum="1801", typ="Z", obec="Lhota", osoby="zemřelý: Karel Dvořák\x1b[31m")]),
           "obce/lhota-kladno.json": dict(obec="lhota", knihy={}, precteno=[])}


def pust(*a):
    out = io.StringIO()
    with mock.patch.object(im, "stahni", SOUBORY.get), contextlib.redirect_stdout(out):
        return im.main(list(a)), out.getvalue()


class Obec(unittest.TestCase):
    def test_vyber(self):
        for dotaz, ceka in (("Lhota", ["lhota", "lhota-kladno"]), ("lhota-kladno", ["lhota-kladno"]), ("Lhota u Lesa", ["lhota-u-lesa"]),
                            ("Weselcz", ["oselce"]), ("Neznámá", []), ("", [])):
            with self.subTest(dotaz=dotaz):
                self.assertEqual(im.najdi_obec(OBCE, dotaz), ceka)


class Vypis(unittest.TestCase):
    def test_nabidka_stejnojmennych(self):
        kod, out = pust("Lhota")
        self.assertEqual(kod, 0)
        self.assertIn("lhota-kladno – 1 zápisů, okres Kladno", out)

    def test_jmeno_ve_starem_pravopisu(self):
        _, out = pust("Lhota", "--jmeno", "Nováková")
        self.assertIn("vyhovuje 1", out)
        self.assertIn("a/1, snímek 12", out)
        self.assertIn("četl: čtenář", out)
        self.assertIn("Vodítko, ne doklad", out)
        self.assertNotIn("Dvořák", out)

    def test_typ_roky_a_ridici_znaky(self):
        _, out = pust("Lhota", "--typ", "Z", "--od", "1800")
        self.assertIn("Karel Dvořák", out)
        self.assertNotIn("\x1b", out)
        self.assertIn("Nenalezeno neznamená", pust("Lhota", "--jmeno", "Procházka")[1])

    def test_neznama_obec(self):
        self.assertEqual(pust("Neznámá")[0], 1)


class Sit(unittest.TestCase):
    def test_chyby(self):
        for chyba, ceka in ((urllib.error.HTTPError("u", 404, "x", {}, None), None), (urllib.error.HTTPError("u", 500, "x", {}, None), SystemExit), (OSError("x"), SystemExit)):
            with self.subTest(chyba=chyba), mock.patch.object(im.os.path, "exists", return_value=False), mock.patch.object(im.urllib.request, "urlopen", side_effect=chyba):
                if ceka:
                    self.assertRaises(ceka, im.stahni, "obce/x.json")
                else:
                    self.assertIsNone(im.stahni("obce/x.json"))


if __name__ == "__main__":
    unittest.main()
