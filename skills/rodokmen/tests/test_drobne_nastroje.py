"""Drobná vylepšení z poznámek projektu (prosinec 2026): oprava slova v přepisu, dávka čtení nanečisto, přehled mapy knihy,
odkazy po změně adresy osoby, role prarodič, velký výřez a úklid po stažení. Bez sítě, vymyšlená data."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS  # noqa: E402

sys.path.insert(0, str(TOOLS))
import aron_img  # noqa: E402
import cteni  # noqa: E402
import mapa  # noqa: E402
import oprava  # noqa: E402
import ramecek  # noqa: E402
import soubory  # noqa: E402
import ucastnici  # noqa: E402
import zapis  # noqa: E402


class Projekt(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        (self.root / "data").mkdir()

    def uloz(self, cesta, obsah):
        p = self.root / cesta
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(obsah if isinstance(obsah, str) else json.dumps(obsah, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    def nacti(self, cesta):
        return json.loads((self.root / cesta).read_text(encoding="utf-8"))

    def podstrc(self, modul, **hodnoty):
        for k, v in hodnoty.items():
            p = mock.patch.object(modul, k, v)
            p.start()
            self.addCleanup(p.stop)


class NahradaVPrepisu(Projekt):
    def setUp(self):
        super().setUp()
        self.podstrc(zapis, ROOT=str(self.root))
        self.uloz("data/prepisy.json", {"a_1": {"orig": "Josef(?) syn", "cs": "Josef(?) syn a syn"}, "b_2": {"orig": "x", "cs": "y"}})

    def nahrad(self, *a):
        with mock.patch.object(sys, "argv", ["zapis.py", "prepisy", *a]), redirect_stdout(io.StringIO()):
            zapis.main()

    def test_nahradi_v_obou_polich(self):
        self.nahrad("a_1", "--nahrad", "(?)", "")
        self.assertEqual(self.nacti("data/prepisy.json"), {"a_1": {"orig": "Josef syn", "cs": "Josef syn a syn"}, "b_2": {"orig": "x", "cs": "y"}})

    def test_odmitne_a_nic_nezmeni(self):
        pred = self.nacti("data/prepisy.json")
        for a in (("a_1", "--nahrad", "chybí", "z"), ("a_1", "--nahrad", "syn", "dcera"), ("nic", "--nahrad", "x", "y"),
                  ("a_1", "--nahrad", "", "y"), ("a_1", "--nahrad", "x"), ("b_2", "--nahrad", "x", "")):   # poslední: prázdný přepis
            with self.assertRaises(SystemExit, msg=a):
                self.nahrad(*a)
        self.assertEqual(self.nacti("data/prepisy.json"), pred)


class DavkaCteni(Projekt):
    def setUp(self):
        super().setUp()
        prac = self.root / "pracovni"
        self.podstrc(cteni, ROOT=str(self.root), SPORY=str(prac / "sporna_cteni.json"), DAVKA=str(prac / "cteni_davka"),
                     PRVNI=str(prac / "cteni_prvni"), CISLA=str(prac / "cteni_klice.json"))
        self.uloz("pracovni/cteni_klice.json", {"d01": "lhota_umrti_1856"})

    def davka(self, prvni, druhe, *volby):
        self.uloz("pracovni/cteni_davka/cteni_d01_1.json", {"klic": "d01", "druh": "Z", **prvni})
        self.uloz("pracovni/cteni_davka/cteni_d01_2.json", {"klic": "d01", "druh": "Z", "pole": druhe})
        out = io.StringIO()
        with redirect_stdout(out):
            kod = cteni.main(["porovnej-davku", *volby])
        return kod, out.getvalue()

    def test_nanecisto_nic_nezapise_a_ukaze_hodnoty(self):
        kod, out = self.davka({"pole": {"vek": "80", "dum": "12"}}, {"vek": "80", "dum": "2"}, "--nanecisto")
        self.assertEqual(kod, 1)
        self.assertIn("dum: neshoda | první: 12 | kontrolní: 2", out)
        self.assertFalse((self.root / "pracovni" / "sporna_cteni.json").exists())
        self.davka({"pole": {"vek": "80", "dum": "12"}}, {"vek": "80", "dum": "2"})
        self.assertEqual([s["pole"] for s in self.nacti("pracovni/sporna_cteni.json")], ["dum"])

    def test_pole_ktere_starsi_prepis_nevede(self):
        kod, out = self.davka({"pole": {"vek": "80"}, "z_prepisu": True}, {"vek": "80", "dum": "2"})
        self.assertEqual(kod, 1)   # ověřený zápis to není
        self.assertIn("neověřený", out)
        self.assertIn("starší přepis nevede: dum", out)
        self.assertEqual(self.nacti("pracovni/sporna_cteni.json"), [])
        for prvni in ({"pole": {"vek": "80"}}, {"pole": {"vek": "80", "dum": ""}, "z_prepisu": True}):   # jinak dál spor
            self.davka(prvni, {"vek": "80", "dum": "2"})
            self.assertEqual([s["pole"] for s in self.nacti("pracovni/sporna_cteni.json")], ["dum"])
            self.uloz("pracovni/sporna_cteni.json", [])


class PrehledMapy(Projekt):
    def hledej(self, svazek):
        r = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / "mapa.py"), "hledej", "aron", svazek], capture_output=True, text=True,
                           encoding="utf-8", env=dict(os.environ, RODOKMEN_MAPY=str(self.root / "mapy")))
        return r.returncode, json.loads(r.stdout)

    def test_bez_filtru(self):
        self.assertEqual((self.hledej("0a1b2c3d")[0], self.hledej("0a1b2c3d")[1]["stav"]), (1, "nezname"))
        with mock.patch.dict(os.environ, RODOKMEN_MAPY=str(self.root / "mapy")):
            mapa.zapis_stranu({"portal": "aron", "svazek": "0a1b2c3d", "snimek": 7, "typ": "rejstřík", "od": "A", "do": "C"})
            mapa.snimek("aron", "0a1b2c3d", 3)
        kod, r = self.hledej("0a1b2c3d")
        self.assertEqual((kod, r["stav"], r["bez_popisu"]), (0, "prehled", 1))
        self.assertEqual(r["stranky"], [{"snimek": 7, "typ": "rejstřík", "od": "A", "do": "C", "kvalita": "dobrá"}])


class StareOdkazy(Projekt):
    def test_zmena_jmena_vypise_odkazy(self):
        self.podstrc(oprava, ROOT=str(self.root), chyby_kontroly=lambda: set())
        self.podstrc(zapis, ROOT=str(self.root))
        self.uloz("data/osoby.py", 'P = {\n 2: dict(n="Josef Ukázka", y="* 1850", st="doc", f=["* 1850 Lhota"]),\n}\n'
                                   'RODINA = {\n}\nSIDE = []\nLINES = {}\nSAME = {}\nISSUES = []\n')
        self.uloz("data/pribeh.md", "[Josef](/osoba/josef-ukazka-1850/) a [jiný](/osoba/josef-ukazka-1850-3/)\n")
        self.uloz("pracovni/o.json", {"duvod": "čtení", "doklad": "křest", "zmeny": [
            {"soubor": "osoby", "klic": 2, "pole": {"n": "Josef Ukázkový"}}]})
        out = io.StringIO()
        with redirect_stdout(out):
            kod = oprava.main(["pracovni/o.json"])
        self.assertEqual(kod, 0, out.getvalue())
        self.assertIn("data/pribeh.md: 1× odkaz /osoba/josef-ukazka-1850/, stránka má teď adresu /osoba/josef-ukazkovy-1850/", out.getvalue())
        self.assertIn("/osoba/josef-ukazka-1850/", (self.root / "data" / "pribeh.md").read_text(encoding="utf-8"))   # text sám nemění


class Ostatni(Projekt):
    def test_role_prarodic(self):
        self.assertEqual(ucastnici.over({"ucastnici": [{"jmeno": "Václav Ukázka", "role": "prarodič"}]}, {}), [])

    def test_velky_vyrez(self):
        self.assertIn("celá stránka", ramecek.velky_vyrez([[0, 0.40, 1, 0.42], [0, 0.42, 1, 0.45]]))
        for boxy in ([[0, 0.2, 1, 0.6]], [[0, 0.1, 1, 0.12], [0, 0.8, 1, 0.82]], []):
            self.assertIsNone(ramecek.velky_vyrez(boxy))

    def test_neuklizeny_docasny_soubor_nezastavi_snimek(self):
        out = str(self.root / "s.jpg")
        self.podstrc(aron_img, magick=lambda: "magick", get=lambda *a, **k: b"x")
        self.podstrc(aron_img.cache, pripona=lambda d: ".jpg", cely=lambda d: True, odvod=lambda *a: True)
        self.podstrc(soubory.time, sleep=lambda s: None)
        self.podstrc(aron_img.subprocess, run=lambda *a, **k: mock.Mock(stdout="100 200"))
        err = io.StringIO()
        with mock.patch.object(os, "remove", side_effect=PermissionError(13, "obsazeno")), redirect_stderr(err):
            self.assertEqual(aron_img.fetch_sken("https://example.org/x", 1, out), (out, (100, 200)))
        self.assertIn("smaž ho později", err.getvalue())


if __name__ == "__main__":
    unittest.main()
