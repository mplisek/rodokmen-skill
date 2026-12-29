"""Opravy nástrojů z poznámek projektu: nápověda a chybějící argumenty (mista, mapa), vnořený svazek, zmínka o dítěti s číslem,
zajímavosti bez rodu, zkrácené apu_id, díly výřezu na výšku, barevný profil snímku a nová osoba s otázkou v jedné dávce.
Dočasný projekt s ukázkou, bez sítě."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))
import obraz  # noqa: E402

MAGICK = obraz.najdi_magick()


class Poznamky(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.p = Path(self._tmp.name)
        self.assertEqual(novy_projekt(self.p, "--ukazka").returncode, 0)
        (self.p / "pracovni").mkdir(exist_ok=True)

    def tearDown(self):
        self._tmp.cleanup()

    def cti(self, cesta):
        return (self.p / cesta).read_text(encoding="utf-8")

    def pis(self, cesta, obsah):
        text = obsah if isinstance(obsah, str) else json.dumps(obsah, ensure_ascii=False)
        (self.p / cesta).write_text(text, encoding="utf-8")

    def test_mista_napoveda_a_neznama_volba_nic_nezalozi(self):
        pred = self.cti("data/mista.json")
        r = spust(self.p, "mista.py", "pridej", "--help", check=False)
        self.assertIn("mista.py pridej", r.stdout + r.stderr)
        self.assertEqual(spust(self.p, "mista.py", "pridej", "--pomoc", check=False).returncode, 1)
        self.assertEqual(self.cti("data/mista.json"), pred)

    def test_kontrola_snatek_se_jmenem_bez_mista_neni_chybejici_obec(self):
        with open(self.p / "data" / "osoby.py", "a", encoding="utf-8") as f:
            f.write('\nP[2].setdefault("f", []).extend(["× 1901 Josef Neznámý", "× 1902, Anna Neznámá", "× II. Marie Cizí"])\n')
        r = spust(self.p, "kontrola.py", check=False)
        for jmeno in ("Neznám", "Marie Cizí"):
            self.assertNotIn(jmeno, r.stdout)

    def test_mapa_bez_argumentu_vypise_tvar(self):
        for prikaz in ("stav", "hledej", "zapis", "snimek"):
            r = spust(self.p, "mapa.py", prikaz, check=False)
            self.assertEqual(r.returncode, 2, prikaz)
            self.assertIn(f"mapa.py {prikaz}", r.stderr)

    def test_vnoreny_svazek_zapis_odmitne_a_kontrola_hlasi(self):
        pred = self.cti("data/svazky.json")
        self.pis("pracovni/sv.json", {"novy": {"archiv": "A", "svazek": "N"}})
        r = spust(self.p, "zapis.py", "svazky", "novy", "pracovni/sv.json", check=False)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.cti("data/svazky.json"), pred)
        svazky = json.loads(pred)
        svazky.update({"vnoreny": {"vnoreny": {"svazek": "N"}}, "holy": {"archiv": "A"}})
        self.pis("data/svazky.json", svazky)
        out = spust(self.p, "kontrola.py", check=False).stdout
        self.assertIn("CHYBA: svazek vnoreny", out)
        self.assertIn("svazek holy: chybí pole", out)

    def test_zminka_o_diteti_s_cislem_neni_cislo_rodice(self):
        sys.path.insert(0, str(TOOLS))
        import kontrola
        P = {4: dict(n="Josef Vzorný", f=["syn Jan (2) pokřtěn 1850"]), 2: dict(n="Jan Vzorný", f=[]),
             9: dict(n="Karel Vzorný", f=["syn Jana (2)"])}
        varovani = kontrola.kekule(P)
        self.assertFalse([w for w in varovani if "osoba 4" in w], varovani)
        self.assertTrue([w for w in varovani if "osoba 9" in w], varovani)   # 2. pád = „je synem“, číslo nesedí

    def test_zajimavosti_bez_rodu_jen_s_pristupy(self):
        self.pis("data/zajimavosti.md", "## Bez rodu\n\nText.\n\n## S rodem\n\nRod: [Nováci](/rod/novakovi/)\n\nText.\n\n"
                                        "## Obecná\n<!-- obecná -->\nText.\n")
        web = json.loads(self.cti("data/web.json"))
        web.pop("pristupy", None)
        self.pis("data/web.json", web)
        self.assertNotIn("oddílů bez rodu", spust(self.p, "kontrola.py", check=False).stdout)
        web["pristupy"] = [{"nazev": "Rodina", "rody": [8]}]
        self.pis("data/web.json", web)
        out = spust(self.p, "kontrola.py", check=False).stdout
        self.assertIn("1 oddílů bez rodu", out)
        self.assertIn("„Bez rodu“", out)

    def test_aron_zkracene_id(self):
        import aron_img
        cele = "0123abcd-1111-2222-3333-444455556666"
        puvodni = aron_img.ROOT, aron_img.CACHE
        aron_img.ROOT, aron_img.CACHE = str(self.p), str(self.p / "pracovni" / ".cache_aron")
        try:
            self.pis("data/svazky.json", {"0123abcd": {"url": f"https://aron.vychodoceskearchivy.cz/apu/{cele}"}})
            self.assertEqual(aron_img.cele_apu("0123abcd"), cele)
            self.assertEqual(aron_img.cele_apu(cele), cele)
            with self.assertRaises(SystemExit):
                aron_img.cele_apu("ffffffff")
        finally:
            aron_img.ROOT, aron_img.CACHE = puvodni

    def test_nova_osoba_s_otazkou_v_jedne_davce(self):
        self.pis("pracovni/o.json", {"duvod": "nález", "doklad": "sken", "zmeny": [
            {"soubor": "osoby", "skupina": "RODINA", "klic": "anna-nova-1850", "nove": True,
             "pole": {"n": "Anna Nová", "sex": "F", "otec": 8, "st": "fam"}},
            {"soubor": "issues", "nove": True, "pole": {"k": "anna-nova-1850", "otazka": "Kdy zemřela?", "stav": "otevřené"}}]})
        r = spust(self.p, "oprava.py", "pracovni/o.json", check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        ns = {}
        exec(self.cti("data/osoby.py"), ns)
        self.assertEqual(ns["RODINA"]["anna-nova-1850"]["y"], "")

    @unittest.skipUnless(MAGICK, "chybí ImageMagick")
    def test_dily_i_na_vysku(self):
        src = self.p / "pracovni" / "dvojstrana.jpg"
        subprocess.run([MAGICK, "-size", "2600x2400", "xc:white", str(src)], check=True)
        r = spust(self.p, "vyrez.py", src, "radek", "0,0,1,1", "--out", self.p / "pracovni" / "v", "--dily", check=False)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(os.listdir(self.p / "pracovni" / "v")), [f"radek_{x}.jpg" for x in "abcd"])
        self.assertIn("y 0.1667–1.0000", r.stdout)

    @unittest.skipUnless(MAGICK, "chybí ImageMagick")
    def test_profil_snimku_se_prevede_do_srgb(self):
        icc = self.p / "pracovni" / "srgb.icc"
        icc.write_bytes(obraz.srgb_icc())
        holy, s_profilem = self.p / "pracovni" / "holy.jpg", self.p / "pracovni" / "profil.jpg"
        subprocess.run([MAGICK, "-size", "40x40", "xc:#c8a080", str(holy)], check=True)
        subprocess.run([MAGICK, str(holy), "-profile", str(icc), str(s_profilem)], check=True)
        self.assertEqual(obraz.na_srgb(MAGICK, str(holy)), [])
        parametry = obraz.na_srgb(MAGICK, str(s_profilem))
        self.assertEqual(parametry[0], "-profile")
        r = subprocess.run([MAGICK, str(s_profilem), *parametry, "-format", "%[fx:int(255*r)] %[fx:int(255*b)]", "info:"],
                           capture_output=True, text=True, check=True)
        cervena, modra = map(int, r.stdout.split())
        self.assertAlmostEqual(cervena, 200, delta=4)   # sRGB → sRGB barvu nezmění = profil je platný
        self.assertAlmostEqual(modra, 128, delta=4)


if __name__ == "__main__":
    unittest.main()
