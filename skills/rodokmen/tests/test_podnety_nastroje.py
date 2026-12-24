"""Podněty z projektu (prosinec 2026): zamčený soubor při zápisu dat, useknutý přenos z ARONu, svazek podle signatury,
hlídače po přeinstalaci Pythonu a příkazy podle systému. Bez sítě, vymyšlená data."""
import http.client
import io
import json
import os
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS  # noqa: E402

sys.path.insert(0, str(TOOLS))
import aron_img  # noqa: E402
import kontrola  # noqa: E402
import mapa  # noqa: E402
import oprava  # noqa: E402
import prikazy  # noqa: E402
import soubory  # noqa: E402
import zapis  # noqa: E402

REPLACE = os.replace


def zamceno(jmeno, kolikrat=10**6):
    """os.replace, který na cíl daného jména kolikrát skončí PermissionError (jako OneDrive na Windows)."""
    zbyva = [kolikrat]

    def f(z, na):
        if os.path.basename(na) == jmeno and zbyva[0] > 0:
            zbyva[0] -= 1
            raise PermissionError(5, "obsazeno")
        return REPLACE(z, na)
    return mock.patch.object(os, "replace", f)


class Slozka(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = self.root / "data"
        self.data.mkdir()
        p = mock.patch.object(soubory.time, "sleep", lambda s: None)
        p.start()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(p.stop)

    def uloz(self, jmeno, obsah):
        text = obsah if isinstance(obsah, str) else json.dumps(obsah, ensure_ascii=False, indent=1) + "\n"
        (self.data / jmeno).write_bytes(text.encode("utf-8"))

    def stav(self):
        return {p.name: p.read_bytes() for p in self.data.iterdir()}


class ZamcenySoubor(Slozka):
    def test_kratke_zamceni_se_prekona(self):
        self.uloz("x.json", "staré")
        with zamceno("x.json", 3):
            soubory.zapis_text(self.data / "x.json", "nové")
        self.assertEqual(self.stav(), {"x.json": "nové".encode()})

    def test_trvale_zamceni_necha_puvodni_a_zadny_docasny(self):
        self.uloz("x.json", "staré")
        with zamceno("x.json"), self.assertRaises(PermissionError):
            soubory.zapis_text(self.data / "x.json", "nové")
        self.assertEqual(self.stav(), {"x.json": "staré".encode()})

    def test_obnova_pokracuje_a_nevracene_ohlasi(self):
        self.uloz("a.json", "A2")
        self.uloz("b.json", "B2")
        self.uloz("c.json", "vzniklo navíc")
        with zamceno("a.json"):
            potize = soubory.obnov({str(self.data / "a.json"): b"A1", str(self.data / "b.json"): b"B1", str(self.data / "c.json"): None})
        self.assertEqual(self.stav(), {"a.json": b"A2", "a.json.puvodni": b"A1", "b.json": b"B1"})
        self.assertEqual(len(potize), 1)
        self.assertIn("a.json.puvodni", potize[0])

    def test_smazani_zapisu_je_vse_nebo_nic(self):
        self.uloz("zaznamy.json", [{"klic": "ukazka_1"}, {"klic": "ukazka_2"}])
        self.uloz("prepisy.json", {"ukazka_1": {"orig": "a", "cs": "b"}, "ukazka_2": {"orig": "c", "cs": "d"}})
        pred = self.stav()
        with mock.patch.object(zapis, "ROOT", str(self.root)):
            with zamceno("prepisy.json"), self.assertRaises(SystemExit) as e:
                zapis.smazat("ukazka_1")
            self.assertIn("beze změny", str(e.exception))
            self.assertEqual(self.stav(), pred)
            with redirect_stdout(io.StringIO()):
                zapis.smazat("ukazka_1")
        self.assertEqual([z["klic"] for z in json.loads(self.stav()["zaznamy.json"])], ["ukazka_2"])
        self.assertEqual(list(json.loads(self.stav()["prepisy.json"])), ["ukazka_2"])


class OpravaVratiDavku(Slozka):
    def test_selhani_uprostred_davky_i_u_historie(self):
        self.uloz("osoby.py", "P = {}\nSIDE = []\nLINES = {}\nISSUES = []\n")
        self.uloz("zaznamy.json", [{"klic": "ukazka_1", "svazek": "s", "druh": "S", "datum": "1801", "nazev": "Ukázka", "shrnuti": "x"}])
        self.uloz("mista.json", {"Lhota": {"re": "Lhot", "lat": 49.0, "lon": 15.0}})
        (self.root / "pracovni").mkdir()
        (self.root / "pracovni" / "o.json").write_text(json.dumps({"duvod": "zkouška", "doklad": "ukázka", "zmeny": [
            {"soubor": "zaznamy", "klic": "ukazka_1", "pole": {"druh": "O"}},
            {"soubor": "mista", "klic": "Lhota", "pole": {"lat": 50.0}}]}), encoding="utf-8")
        pred = self.stav()

        def spust():
            out = io.StringIO()
            with redirect_stdout(out):
                kod = oprava.main(["pracovni/o.json"])
            return kod, out.getvalue()
        historie = mock.patch.object(soubory, "pripis", side_effect=PermissionError(5, "obsazeno"))
        with mock.patch.object(oprava, "ROOT", str(self.root)), mock.patch.object(zapis, "ROOT", str(self.root)), \
                mock.patch.object(oprava, "chyby_kontroly", lambda: set()):
            for selhani in (zamceno("mista.json"), historie):
                with selhani:
                    kod, out = spust()
                self.assertEqual(kod, 1, out)
                self.assertIn("vráceno, nic se nezměnilo", out)
                self.assertEqual(self.stav(), pred)
            kod, out = spust()
        self.assertEqual(kod, 0, out)
        self.assertEqual(json.loads(self.stav()["mista.json"])["Lhota"]["lat"], 50.0)
        self.assertEqual(len(self.stav()["opravy.jsonl"].splitlines()), 1)


class UseknutyPrenos(unittest.TestCase):
    def stahni(self, selhani):
        odpoved = mock.MagicMock()
        odpoved.__enter__.return_value.read.side_effect = [http.client.IncompleteRead(b"x")] * selhani + [b"cely"]
        with mock.patch.object(aron_img.urllib.request, "urlopen", return_value=odpoved), mock.patch.object(aron_img.time, "sleep"):
            return aron_img.get("https://example.org/x", binary=True)

    def test_snimek_se_zopakuje(self):
        self.assertEqual(self.stahni(1), b"cely")

    def test_opakovane_useknuti_je_chyba_site(self):
        with self.assertRaises(aron_img.SIT):
            self.stahni(4)


class SvazekPodleSignatury(Slozka):
    def dopln(self, svazek):
        s = [{"svazek": svazek}]
        with mock.patch.object(mapa, "ROOT", str(self.root)):
            mapa.svazek_ze_signatury(s)
        return s[0]["svazek"]

    def test_doplni_klic(self):
        self.assertEqual(self.dopln("712"), "712")   # bez svazky.json se nic nemění
        self.uloz("svazky.json", {"0a1b2c3d": {"svazek": "Lhota, sign.: 712"}, "1a1b2c3d": {"svazek": "Lhota, sign. 7121"},
                                  "2a": {"svazek": "sign. 5"}, "3a": {"svazek": "sign. 5"}})
        self.assertEqual(self.dopln("712"), "0a1b2c3d")
        self.assertEqual(self.dopln("1a1b2c3d"), "1a1b2c3d")
        self.assertEqual(self.dopln("999"), "999")
        with self.assertRaises(ValueError):
            self.dopln("5")


class HlidaceBezProgramu(Slozka):
    def zjisti(self, *hooky):
        (self.root / ".claude").mkdir(exist_ok=True)
        (self.root / ".claude" / "settings.json").write_text(json.dumps(
            {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": list(hooky)}]}}), encoding="utf-8")
        with mock.patch.object(kontrola, "DATA", str(self.data)):
            return kontrola.hlidace_bez_programu()

    def test_chybejici_python(self):
        pryc = str(self.root / "Python315" / "python.exe")
        self.assertEqual(self.zjisti({"command": sys.executable, "args": ["-c", "tools/hlidac_site.py"]}), [])
        self.assertEqual(self.zjisti({"command": pryc, "args": ["-c", "hlidac_site.py"]}, {"command": pryc, "args": ["-c", "hlidac_zapisu.py"]}), [pryc])
        self.assertEqual(self.zjisti({"command": f'"{pryc}" -I -c "hlidac_site.py"'}), [pryc])
        self.assertEqual(self.zjisti({"command": f'"{sys.executable}" -I -c "hlidac_site.py"'}), [])
        self.assertEqual(self.zjisti({"command": "neexistuje_xyz"}), [])   # cizí hook se neřeší

    def test_bez_nastaveni(self):
        with mock.patch.object(kontrola, "DATA", str(self.data)):
            self.assertEqual(kontrola.hlidace_bez_programu(), [])


class PrikazyPodleSystemu(unittest.TestCase):
    def test_windows_a_ostatni(self):
        for system, vstup, ocekavano in (
                ("nt", "spusť python3 -I tools/x.py a", "spusť python -I -X utf8 tools/x.py a"),
                ("nt", "python3 -I -X utf8 x.py", "python -I -X utf8 x.py"),
                ("nt", "python3 <skill>/x.py", "python -X utf8 <skill>/x.py"),
                ("nt", "python3.12 x.py", "python3.12 x.py"),
                ("posix", "python3 -I tools/x.py", "python3 -I tools/x.py")):
            with mock.patch.object(prikazy, "os", types.SimpleNamespace(name=system)):
                self.assertEqual(prikazy.prikaz(vstup), ocekavano)

    def test_napovedy_nastroju_jdou_pres_prikaz(self):
        obojim = {"export_web.py", "portafontium.py"}   # nápověda uvádí oba tvary
        for p in TOOLS.glob("*.py"):
            t = p.read_text(encoding="utf-8")
            if "python3 -I tools/" in "".join(t.split('"""')[1:2]) and "(__doc__" in t and p.name not in obojim:
                self.assertIn("__doc__ = prikaz(__doc__)", t, p.name)


if __name__ == "__main__":
    unittest.main()
