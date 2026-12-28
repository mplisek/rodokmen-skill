"""„Co je nového“ (tools/vydani.py, novinky_pro_web v exportu): porovnání dat, štítky ostrých nasazení v gitu projektu, opravná
vydání, pohled přístupu. Bez sítě, ukázková a vymyšlená data."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))
import export_web  # noqa: E402
import vydani  # noqa: E402


def osoba(n="Jan Ukázka", y="1800–1870", r=(), ano=(), ged=None):
    return dict(n=n, y=y, ged=ged, r=set(r), zije=False, ano=list(ano))


def data(osoby, **jine):
    return dict({n: set() for n in vydani.SEZNAMY[1:]}, osoby=osoby, **jine)


class Rozdil(unittest.TestCase):
    def test_nova_osoba_a_dolozeny_udaj(self):
        s = vydani.rozdil(data({"8": osoba()}, zapisy={"a"}), data({"8": osoba(ano=["N"]), "16": osoba("Petr Ukázka", "1770–1830")}, zapisy={"a", "b"}))
        self.assertEqual((s["osoby"], s["dolozeno"], s["zapisy"]), (["16"], {"8": ["N"]}, ["b"]))

    def test_precislovani_neni_novinka(self):
        self.assertTrue(vydani.prazdny(vydani.rozdil(data({"teta": osoba()}), data({"8": osoba()}))))
        self.assertTrue(vydani.prazdny(vydani.rozdil(data({"teta": osoba(ged="I1")}), data({"8": osoba("Johann Ukázka", "1801", ged="I1")}))))

    def test_opravene_jmeno_nebo_rok_neni_novinka(self):
        self.assertTrue(vydani.prazdny(vydani.rozdil(data({"8": osoba()}), data({"8": osoba("Johann Ukázka")}))))

    def test_nahrazeny_predek_je_nova_osoba(self):
        self.assertEqual(vydani.rozdil(data({"8": osoba()}), data({"8": osoba("Matěj Jiný", "1790–1850")}))["osoby"], ["8"])

    def test_smazane_se_nehlasi(self):
        self.assertTrue(vydani.prazdny(vydani.rozdil(data({"8": osoba()}, zapisy={"a"}), data({}))))


class ProWeb(unittest.TestCase):
    """Převod soupisu na to, co přístup vidí."""
    def setUp(self):
        o = lambda y, **k: dict(dict(y=y, note="", facts=[], doklady={"N": "ano", "Z": "hledat"}), **k)   # noqa: E731
        self.site = dict(people={"a": o("1800–1870"), "zije": o("2001"), "skryta": o("1850–1900", skryto=True)},
                         records=[dict(key="z1", people=["a"])], docs=[dict(img="d1")], pribehy={"p": "Příběh"},
                         lines={"rod": dict(k=8)}, rody_osob={"a": "rod"}, issues=[dict(title="Kdo?", text="Jan.", stav="vyřešeno", person="a", rod=None)])
        self.v = [("2026-01-02", dict(osoby=["1", "2", "3", "4"], dolozeno={}, zapisy=["z1", "cizi"], dokumenty=["d1", "cizi"],
                                      pribehy=["p", "cizi"], zajimavosti=["Mlýn", "Cizí"], otazky=["Kdo?", "Cizí?"]))]

    def web(self, vydani_=None, spravce=False):
        adresa = {"1": "a", "2": "zije", "3": "skryta"}.get
        return export_web.novinky_pro_web(vydani_ or self.v, self.site, adresa, lambda k: {8}, {"Mlýn"}, spravce)

    def test_jen_co_pristup_vidi(self):
        v = self.web()[0]
        self.assertEqual(v["oddily"], [dict(rod="rod", osoby=["a"], dolozeno=[], zapisy=["z1"])])
        self.assertEqual((v["dokumenty"], v["zajimavosti"], [p["slug"] for p in v["pribehy"]], v["otazky"]),
                         (["d1"], ["Mlýn"], ["p"], [dict(title="Kdo?", person="a")]))

    def test_zijici_jen_spravci(self):
        self.assertEqual(self.web(spravce=True)[0]["oddily"][0]["osoby"], ["a", "zije", "skryta"])

    def test_dolozeny_udaj_ktery_uz_neplati(self):
        v = self.web([("2026-01-02", dict(osoby=[], dolozeno={"1": ["N", "Z"]}))])[0]
        self.assertEqual(v["oddily"][0]["dolozeno"], [dict(slug="a", co=["N"])])

    def test_vydani_bez_viditelnych_novinek_vypadne(self):
        self.assertEqual(self.web([("2026-01-02", dict(osoby=["4"], zapisy=["cizi"]))]), [])


class Nasazeni(unittest.TestCase):
    """Celý postup nad ukázkovým projektem v dočasném repozitáři."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.t.cleanup)
        self.p = Path(self.t.name) / "p"
        r = novy_projekt(self.p, "--ukazka")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.git("init", "-q")
        self.uloz()

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *a], cwd=self.p,
                              check=True, capture_output=True, text=True, encoding="utf-8").stdout

    def uloz(self):
        self.git("config", "user.name", "T")
        self.git("config", "user.email", "t@example.com")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "data")

    def zajimavost(self, nadpis):
        with open(self.p / "data" / "zajimavosti.md", "a", encoding="utf-8") as f:
            f.write(f"\n## {nadpis}\n\nText.\n")

    def nasad(self):
        spust(self.p, "vydani.py", "pred")
        return spust(self.p, "vydani.py", "stitek").stdout

    def web(self):
        spust(self.p, "export_web.py")
        return [(v["jmeno"], v["zajimavosti"]) for v in json.loads((self.p / "web/src/data/site.json").read_text(encoding="utf-8"))["novinky"]]

    def test_cely_postup(self):
        self.assertEqual(self.web(), [])                       # bez štítku nic
        self.assertIn("(vydani)", self.nasad())                # první nasazení: jen štítek
        self.assertFalse((self.p / "data" / "vydani").exists())
        self.zajimavost("Nový mlýn")
        self.assertEqual(self.web(), [(None, ["Nový mlýn"])])  # náhled: připravované vydání
        r = spust(self.p, "vydani.py", "pred", check=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("zajimavosti.md", r.stderr)              # neuložená data nasazení zastaví
        self.uloz()
        spust(self.p, "vydani.py", "pred")
        spust(self.p, "vydani.py", "pred")                     # nahrání selhalo a opakuje se: pořád jedno vydání
        self.assertEqual(len(list((self.p / "data/vydani").glob("*.json"))), 1)
        self.assertEqual(self.git("status", "--porcelain"), "")
        jmeno = next((self.p / "data/vydani").glob("*.json")).stem
        self.assertEqual(self.web(), [(jmeno, ["Nový mlýn"])])
        self.assertIn(f"web-{jmeno} (vydani)", spust(self.p, "vydani.py", "stitek").stdout)
        self.assertEqual(self.web(), [(jmeno, ["Nový mlýn"])])
        # oprava: novinka zůstane venku nehlášená a přijde až s dalším vydáním
        self.zajimavost("Starý most")
        self.uloz()
        spust(self.p, "vydani.py", "oprava")
        self.assertEqual(self.web(), [(jmeno, ["Nový mlýn"])])
        self.assertIn("(oprava)", self.nasad())
        self.assertEqual(self.web()[0], (None, ["Starý most"]))
        self.assertIn("(vydani)", self.nasad())
        self.assertEqual([z for _, z in self.web()], [["Starý most"], ["Nový mlýn"]])
        self.assertIn("(oprava)", self.nasad())                # nasazení bez novinek nic nemění
        self.assertEqual(len(self.web()), 2)
        # jiný počítač bez štítků: nic nesmazat, zastavit
        for s in self.git("tag").split():
            self.git("tag", "-d", s)
        self.assertEqual(spust(self.p, "vydani.py", "pred", check=False).returncode, 1)
        self.assertEqual(len(self.web()), 2)

    def test_zpetny_stitek(self):
        prvni = self.git("rev-parse", "HEAD").strip()
        self.zajimavost("Nový mlýn")
        self.uloz()
        spust(self.p, "vydani.py", "stitek", "--commit", prvni, "--datum", "2026-01-02")
        self.assertIn("Od vydání 2. 1. 2026: zajímavosti: 1", spust(self.p, "vydani.py", "prehled").stdout)

    def test_projekt_bez_gitu_nasadi(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            novy_projekt(Path(t) / "p", "--ukazka")
            self.assertIn("není v gitu", spust(Path(t) / "p", "vydani.py", "pred").stdout)
            spust(Path(t) / "p", "vydani.py", "stitek")


if __name__ == "__main__":
    unittest.main()
