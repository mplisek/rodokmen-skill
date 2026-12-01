"""Poznámky z bádání, druhá várka: povýšení a smazání osoby (oprava.py), zápis k domu (nalez.py --dum, kontrola.py), datum na
začátku odstavce v textech pro web a malá osada podle sousední obce (mista.py). Dočasný projekt s ukázkou, bez sítě."""
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))


class Osoby(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.p = Path(self._tmp.name)
        self.assertEqual(novy_projekt(self.p, "--ukazka").returncode, 0)
        (self.p / "pracovni").mkdir(exist_ok=True)
        ns = runpy.run_path(str(self.p / "data" / "osoby.py"))
        # volné liché a sudé číslo: rodiče nejvyššího předka bez rodičů
        self.dite = max(k for k in ns["P"] if 2 * k not in ns["P"] and 2 * k not in ns.get("SAME", {}))
        self.cil = 2 * self.dite

    def tearDown(self):
        self._tmp.cleanup()

    def oprava(self, *zmeny):
        d = {"duvod": "zkouška", "doklad": "zkouška", "zmeny": list(zmeny)}
        (self.p / "pracovni" / "o.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return spust(self.p, "oprava.py", "pracovni/o.json", check=False)

    def osoby(self):
        return runpy.run_path(str(self.p / "data" / "osoby.py"))

    def nova(self, klic, **pole):
        return {"soubor": "osoby", "skupina": "RODINA", "klic": klic, "nove": True,
                "pole": dict({"n": "Jan Zkušební", "sex": "M", "st": "fam"}, **pole)}

    def test_povyseni_prepise_odkazy(self):
        r = self.oprava(self.nova("jan-zk"), self.nova("syn-zk", otec="jan-zk"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        zaz = json.loads((self.p / "data" / "zaznamy.json").read_text(encoding="utf-8"))
        zaz[0].setdefault("ucastnici", []).append({"osoba": "jan-zk", "role": "kmotr"})
        (self.p / "data" / "zaznamy.json").write_text(json.dumps(zaz, ensure_ascii=False), encoding="utf-8")
        r = self.oprava({"soubor": "osoby", "skupina": "RODINA", "klic": "jan-zk", "povys": self.cil})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        ns = self.osoby()
        self.assertNotIn("jan-zk", ns["RODINA"])
        self.assertEqual(ns["P"][self.cil]["n"], "Jan Zkušební")
        self.assertNotIn("sex", ns["P"][self.cil])
        self.assertEqual(ns["RODINA"]["syn-zk"]["otec"], self.cil)
        zaz = json.loads((self.p / "data" / "zaznamy.json").read_text(encoding="utf-8"))
        self.assertIn(str(self.cil), [u.get("osoba") for u in zaz[0]["ucastnici"]])
        self.assertIn("vypadla pole sex", r.stdout)

    def test_povyseni_hlida_cislo_a_pohlavi(self):
        self.assertEqual(self.oprava(self.nova("jan-zk")).returncode, 0)
        pred = (self.p / "data" / "osoby.py").read_bytes()
        for cil in (self.dite, self.cil + 1):
            r = self.oprava({"soubor": "osoby", "skupina": "RODINA", "klic": "jan-zk", "povys": cil})
            self.assertEqual(r.returncode, 1, r.stdout)
        r = self.oprava({"soubor": "osoby", "skupina": "RODINA", "klic": "jan-zk", "povys": self.cil}, self.nova("dalsi"))
        self.assertIn("samostatné dávky", r.stdout)
        self.assertEqual((self.p / "data" / "osoby.py").read_bytes(), pred)

    def test_smazani_jen_bez_odkazu(self):
        self.assertEqual(self.oprava(self.nova("jan-zk"), self.nova("syn-zk", otec="jan-zk")).returncode, 0)
        r = self.oprava({"soubor": "osoby", "skupina": "RODINA", "klic": "jan-zk", "smaz": True})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("RODINA syn-zk: otec", r.stdout)
        r = self.oprava({"soubor": "osoby", "skupina": "RODINA", "klic": "syn-zk", "smaz": True})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(set(self.osoby()["RODINA"]) & {"jan-zk", "syn-zk"}, {"jan-zk"})

    def test_dite_s_vysvetlenim(self):
        self.assertIn("polem otec nebo matka", self.oprava(self.nova("jan-zk", dite=1)).stdout)

    def test_zapis_citovany_jen_stavbou_a_volba_dum(self):
        zaz = json.loads((self.p / "data" / "zaznamy.json").read_text(encoding="utf-8"))
        zaz.append({"klic": "dum_zapis", "druh": "S", "datum": "1900", "nazev": "Dům", "shrnuti": "Nájemník."})
        (self.p / "data" / "zaznamy.json").write_text(json.dumps(zaz, ensure_ascii=False), encoding="utf-8")
        hlaska = "zápis dum_zapis: necituje ho"
        self.assertIn(hlaska, spust(self.p, "kontrola.py", check=False).stdout)
        (self.p / "data" / "stavby.py").write_text(
            'D = {"ves-1": dict(nazev="Dům", typ="dum", dum="ves-1", st="prob", popis="x",\n'
            '                    obyvatele=[dict(n="Josef Cizí", st="doc", r=["dum_zapis"])])}\n', encoding="utf-8")
        self.assertNotIn(hlaska, spust(self.p, "kontrola.py", check=False).stdout)
        (self.p / "pracovni" / "x.jpg").write_bytes(b"x")
        vstup = {"klic": "dum_novy", "obraz": "pracovni/x.jpg", "svazek": next(iter(json.loads(
            (self.p / "data" / "svazky.json").read_text(encoding="utf-8")))), "odkaz": "https://example.org/1", "snimek": 1,
            "ramecek": [[0, 0, 1, 1]], "zaznam": {"druh": "S", "datum": "1900", "nazev": "Dům", "shrnuti": "x"},
            "prepis": {"orig": "x", "cs": "x"}}
        (self.p / "pracovni" / "n.json").write_text(json.dumps(vstup, ensure_ascii=False), encoding="utf-8")
        bez = spust(self.p, "nalez.py", "zapis", "pracovni/n.json", check=False).stdout
        self.assertIn("nepatří žádné osobě", bez)
        spatna = spust(self.p, "nalez.py", "zapis", "pracovni/n.json", "--dum", "neni", check=False).stdout
        self.assertIn("stavba „neni“", spatna)
        s_domem = spust(self.p, "nalez.py", "zapis", "pracovni/n.json", "--dum", "ves-1", check=False).stdout
        self.assertNotIn("nepatří žádné osobě", s_domem)
        self.assertNotIn("ODMÍTNUTO", s_domem)


class Texty(unittest.TestCase):
    def test_datum_na_zacatku_neni_seznam(self):
        import export_web
        f = export_web.data_na_zacatku
        self.assertEqual(f("4. května 1760 se narodil."), "4\\. května 1760 se narodil.")
        self.assertEqual(f("Text.\n\n12. 5. 1802 svatba."), "Text.\n\n12\\. 5. 1802 svatba.")
        for beze_zmeny in ("1. Svatba na poslední chvíli", "2. dítě v rodině", "Narodil se 4. května 1760."):
            self.assertEqual(f(beze_zmeny), beze_zmeny)


class Osada(unittest.TestCase):
    def test_osada_nejbliz_sousedni_obci(self):
        import mista
        ves = lambda jmeno, lat: {"class": "place", "type": "hamlet", "lat": str(lat), "lon": "15.8", "display_name": jmeno}
        odpovedi = {"Osada": [ves("Osada daleko", 49.0), ves("Osada blízko", 49.82)], "Sousedov": [ves("Sousedov", 49.8)]}
        puvodni, mista.nominatim = mista.nominatim, lambda par: odpovedi.get(par["q"], [])
        try:
            self.assertEqual(mista.poblizu("Osada, Sousedov, Česko")[2], "Osada blízko")
            self.assertIsNone(mista.poblizu("Osada, Česko"))
            odpovedi["Osada"] = [ves("Osada daleko", 49.0)]
            self.assertIsNone(mista.poblizu("Osada, Sousedov"))
        finally:
            mista.nominatim = puvodni


if __name__ == "__main__":
    unittest.main()
