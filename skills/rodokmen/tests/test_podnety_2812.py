"""Opravy z poznámek projektu (28. 12. 2026): stažení po nepovedeném otevření, profil skeneru ve snímku, stránkování knih Matriculy,
souběžná přestavba rejstříku, vady účastníků už v náhledu nálezu, pořadí argumentů aron_img. Bez sítě, vymyšlená data."""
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
from pomocne import TOOLS, novy_projekt  # noqa: E402

sys.path.insert(0, str(TOOLS))
import cache  # noqa: E402
import matricula  # noqa: E402
import nalez  # noqa: E402
import obraz  # noqa: E402
import prohlizec  # noqa: E402
import rejstrik  # noqa: E402

MAGICK = obraz.najdi_magick()
WEB = "ebadatelna.soapraha.cz"
A = f"https://{WEB}/d/1/10"


def se_profilem(cesta):
    """Vyrobí JPEG s barevným profilem rozděleným do dvou bloků APP2 (jako skenery Omniscan)."""
    subprocess.run([MAGICK, "-size", "300x200", "gradient:red-blue", str(cesta)], check=True)
    d = Path(cesta).read_bytes()
    icc = bytearray(obraz.srgb_icc() + b"\0" * 70000)
    icc[0:4] = len(icc).to_bytes(4, "big")
    bloky = b""
    for i, cast in enumerate((bytes(icc[:65000]), bytes(icc[65000:])), 1):
        telo = b"ICC_PROFILE\0" + bytes([i, 2]) + cast
        bloky += b"\xff\xe2" + (len(telo) + 2).to_bytes(2, "big") + telo
    Path(cesta).write_bytes(d[:2] + bloky + d[2:])


class StazeniPoChybe(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        for p in (mock.patch.object(prohlizec, "ROOT", t.name), mock.patch.object(prohlizec, "web_zastaven", return_value=None),
                  mock.patch.object(prohlizec, "klik_se_stazenim", side_effect=lambda page, sel, cil: self.uloz(cil))):
            p.start()
            self.addCleanup(p.stop)
        self.root = Path(t.name)
        self.page = mock.MagicMock(url=A)
        self.page.inner_text.return_value = "kniha"
        self.st = {"host": WEB, "posledni": 0}

    def uloz(self, cil):
        os.makedirs(os.path.dirname(cil), exist_ok=True)
        Path(cil).write_bytes(b"\xff\xd8\xff\xd9")
        return True

    def akce(self, co, ted, **a):
        return prohlizec.akce(co, a, self.page, self.st, WEB, ted, spi=lambda s: None)

    def test_stary_snimek_se_neulozi_pod_novym_cislem(self):
        self.page.goto.side_effect = TimeoutError("Timeout 60000ms exceeded")
        with self.assertRaises(prohlizec.Stop):   # „neodpověděl“, archiv zatím nezastaví
            self.akce("otevri", 1000, url=A[:-2] + "11")
        self.assertEqual((self.st["posledni"], len(self.st["otevreni"])), (1000, 1))   # i neúspěch se počítá do tempa
        self.st = json.loads(json.dumps(self.st))                                      # stav přežije další spuštění nástroje
        with self.assertRaises(prohlizec.Stop) as e:
            self.akce("klik", 1100, selektor="x", stahni="pracovni/11.jpg")
        self.assertIn("/d/1/11", str(e.exception))
        self.assertFalse((self.root / "pracovni" / "11.jpg").exists())
        self.page.goto.side_effect = None
        self.page.goto.return_value = mock.Mock(status=200)
        self.akce("otevri", 1200, url=A[:-2] + "11")
        self.page.url = A[:-2] + "11"
        self.assertIn(f"ze stránky {self.page.url}", self.akce("klik", 1300, selektor="x", stahni="pracovni/11.jpg"))

    def test_pozde_nactena_stranka_stahnout_jde(self):
        self.st["neotevreno"] = {"url": A[:-2] + "11", "zbyla": A}
        self.page.url = A[:-2] + "11"
        self.assertIn("staženo", self.akce("klik", 1100, selektor="x", stahni="pracovni/11.jpg"))


@unittest.skipUnless(MAGICK, "chybí ImageMagick")
class ProfilSkeneru(unittest.TestCase):
    def test_kopie_a_nahled_bez_profilu_original_beze_zmeny(self):
        with tempfile.TemporaryDirectory() as d:
            vadny, bezny = Path(d) / "s.jpg", Path(d) / "b.jpg"
            se_profilem(vadny)
            subprocess.run([MAGICK, "-size", "300x200", "gradient:red-blue", str(bezny)], check=True)
            pred = vadny.read_bytes()
            self.assertEqual((obraz.profil_skeneru(vadny), obraz.profil_skeneru(bezny)), (True, False))
            kopie = obraz.kopie_ke_cteni(str(vadny))
            self.assertEqual(os.path.basename(kopie), "s_cteni.jpg")
            self.assertFalse(obraz.profil_skeneru(kopie))
            self.assertIsNone(obraz.kopie_ke_cteni(str(bezny)))
            self.assertEqual(vadny.read_bytes(), pred)
            nahled = os.path.join(d, "n.jpg")
            self.assertTrue(cache.odvod(str(vadny), nahled, zmenseni=2))
            self.assertFalse(obraz.profil_skeneru(nahled))
            rozdil = subprocess.run([MAGICK, "compare", "-metric", "RMSE", kopie, str(bezny), "null:"], capture_output=True, text=True).stderr
            self.assertLess(float(rozdil.split("(")[1].split(")")[0]), 0.03)   # profil je sRGB: barvy zůstaly

    def test_useknuty_soubor_nespadne(self):
        with tempfile.TemporaryDirectory() as d:
            for i, obsah in enumerate((b"", b"\xff\xd8", b"\xff\xd8\xff\xe2\xff", b"\xff\xd8\xff\xe2\x00\x00", b"\x89PNG")):
                p = Path(d) / f"{i}.jpg"
                p.write_bytes(obsah)
                self.assertFalse(obraz.profil_skeneru(p))


class MatriculaKnihy(unittest.TestCase):
    @staticmethod
    def stranka(cisla, posledni):
        radky = "".join(f'<tr> <td nowrap>x</td> <td>K{c}</td> <td>1800</td> <a href="/en/z/fara/k{c}/" target="_blank">o</a></tr>'
                        f'<tr class="collapse"><td></td></tr>' for c in cisla)
        return radky + "".join(f'<a class="page-link" href="?page={i}">{i}</a>' for i in (2, posledni) if posledni > 1)

    def knihy(self, stranky):
        out, err, dotazy = io.StringIO(), io.StringIO(), []

        def get(cesta, strana=1):
            dotazy.append(strana)
            return stranky[strana - 1]
        with mock.patch.object(matricula, "get", get), redirect_stdout(out), redirect_stderr(err):
            matricula.knihy("z/fara")
        return [r.split(" | ")[0] for r in out.getvalue().splitlines()], err.getvalue(), dotazy

    def test_vsechny_stranky(self):
        k, err, dotazy = self.knihy([self.stranka([1, 2], 3), self.stranka([3], 3), self.stranka([4], 3)])
        self.assertEqual((k, err, dotazy), (["z/fara/k1", "z/fara/k2", "z/fara/k3", "z/fara/k4"], "", [1, 2, 3]))

    def test_jedna_stranka_a_neuplny_vypis(self):
        self.assertEqual(self.knihy([self.stranka([1], 1)])[2], [1])
        k, err, dotazy = self.knihy([self.stranka([1], 5)] * 5)   # web by stránku ignoroval: žádná smyčka
        self.assertEqual((len(k), dotazy), (1, [1, 2]))
        self.assertIn("není úplný", err)

    def test_adresa_stranky(self):
        with mock.patch.object(matricula.urllib.request, "urlopen") as u:
            u.return_value.__enter__.return_value.read.return_value = b""
            matricula.get("z/fara", 3)
            matricula.get("z/fara")
        self.assertEqual([c.args[0].full_url for c in u.call_args_list], [matricula.BASE + "z/fara/?page=3", matricula.BASE + "z/fara/"])


class SoubeznyRejstrik(unittest.TestCase):
    def test_vic_spusteni_naraz(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            procesy = [subprocess.Popen([sys.executable, "-I", "-X", "utf8", str(p / "tools" / "rejstrik.py"), "osoba", "8"], cwd=p,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(5)]
            for x in procesy:
                _, err = x.communicate(timeout=120)
                self.assertEqual((x.returncode, err), (0, b""))
            self.assertEqual([f.name for f in (p / "pracovni").glob("rejstrik.sqlite*")], ["rejstrik.sqlite"])

    def test_zamcena_databaze(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(rejstrik, "DB", os.path.join(d, "r.sqlite")), \
                mock.patch.object(rejstrik, "_postav", side_effect=lambda tmp, o: Path(tmp).write_bytes(b"x")), \
                mock.patch.object(rejstrik.time, "sleep"), \
                mock.patch.object(rejstrik.os, "replace", side_effect=PermissionError(5, "zamčeno")) as presun:
            with mock.patch.object(rejstrik, "hotovy", return_value="o"):   # stejný rejstřík mezitím postavil někdo jiný
                rejstrik.postav("o")
            self.assertEqual(presun.call_count, 1)
            with mock.patch.object(rejstrik, "hotovy", return_value="jiný"), self.assertRaises(SystemExit) as e:
                rejstrik.postav("o")
            self.assertIn("znovu", str(e.exception))
            self.assertEqual(os.listdir(d), [])


class NahledNalezu(unittest.TestCase):
    def test_vady_ucastniku_a_druhu(self):
        ns = {"P": {8: {"n": "Jan Vzorný"}}, "RODINA": {}}
        with mock.patch.object(nalez, "nacti_osoby", return_value=ns):
            def vady(**z):
                return nalez.vady_zaznamu({"klic": "x", "zaznam": z})
            self.assertIn("role: křtěnec, otec", " ".join(vady(druh="O", ucastnici=[{"osoba": "8", "role": "otec ženicha"}])))
            self.assertIn("druh", " ".join(vady(druh="K")))
            self.assertEqual(vady(druh="O", ucastnici=[{"osoba": "8", "role": "ženich"}]), [])
            self.assertEqual(nalez.vady_zaznamu({"klic": "x"}), [])   # náhled bez rozepsaného zápisu


class PoradiArgumentu(unittest.TestCase):
    def test_aron_info_napred(self):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(TOOLS / "aron_img.py"), "info", "0a1b2c3d"], capture_output=True,
                           text=True, encoding="utf-8")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("aron_img.py 0a1b2c3d info", r.stderr)


if __name__ == "__main__":
    unittest.main()
