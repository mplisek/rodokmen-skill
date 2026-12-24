"""tools/cteni.py: první a kontrolní čtení po pevných polích; shoda po normalizaci = ověřeno, neshoda = spor pro uživatele
v pracovni/sporna_cteni.json (žádné třetí čtení). Analyza/zjednoduseni-badani.md, 3.1 a 3.2. Bez sítě, vymyšlené hodnoty."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS  # noqa: E402


class Cteni(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.p = Path(self._tmp.name)
        (self.p / "tools").mkdir()
        (self.p / "pracovni").mkdir()
        for n in ("cteni.py", "jmena.py", "prikazy.py", "soubory.py"):
            shutil.copy(TOOLS / n, self.p / "tools" / n)

    def tearDown(self):
        self._tmp.cleanup()

    def cteni(self, *a):
        return subprocess.run([sys.executable, "-I", "-X", "utf8", str(self.p / "tools" / "cteni.py"), *a], cwd=self.p,
                              capture_output=True, text=True, encoding="utf-8")

    def dvojice(self, prvni, druhe, druh="Z", necitelne=()):
        for n, pole in ((1, prvni), (2, druhe)):
            d = {"klic": "lhota_umrti_test_1856", "druh": druh, "pole": pole}
            if n == 2 and necitelne:
                d["necitelne"] = list(necitelne)
            (self.p / "pracovni" / f"c{n}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return self.cteni("porovnej", "pracovni/c1.json", "pracovni/c2.json")

    def spory(self):
        p = self.p / "pracovni" / "sporna_cteni.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

    def test_shoda_po_normalizaci_je_overeno(self):
        r = self.dvojice({"datum_umrti": "31. Maji 1856", "vek": "80 let", "dum": "č. 12", "jmeno": "Wenceslaus Vzorny"},
                         {"datum_umrti": "31. května 1856", "vek": "80", "dum": "čp. 12", "jmeno": "Venceslaus Vzorny"})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("ověřený", r.stdout)
        self.assertIn('"overeno": "kontrolni-cteni"', r.stdout)                         # kam zapsat výsledek (18. 11. 2026)
        self.assertIn("--overeno", r.stdout)
        self.assertEqual(self.spory(), [])

    def test_neshoda_jde_do_davky_sporu_pro_uzivatele(self):
        r = self.dvojice({"dum": "12", "vek": "80"}, {"dum": "2", "vek": "80"})
        self.assertEqual(r.returncode, 1, r.stdout)
        s = self.spory()
        self.assertEqual([(x["pole"], x["moznosti"]) for x in s], [("dum", ["12", "2"])])
        self.assertEqual(s[0]["vyrez"], "vyrezy/lhota_umrti_test_1856.jpg")
        self.dvojice({"dum": "12"}, {"dum": "2"})                                        # podruhé spor nezdvojí
        self.assertEqual(len(self.spory()), 1)

    def test_davka_naslepo_neprozradi_klic_a_porovnani_ho_doplni(self):
        (self.p / "data").mkdir()
        (self.p / "vyrezy").mkdir()
        klic = "lhota_umrti_tajny_1856"
        (self.p / "data" / "zaznamy.json").write_text(json.dumps(
            [{"klic": klic, "druh": "Z", "nazev": "Úmrtí Tajného", "shrnuti": "Tajné shrnutí", "svazek": "sv1", "snimek": 7}],
            ensure_ascii=False), encoding="utf-8")
        (self.p / "vyrezy" / f"{klic}.jpg").write_bytes(b"jpg")
        r = self.cteni("davka", klic)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("d01  druh Z  svazek sv1  snímek 7", r.stdout)
        davka = self.p / "pracovni" / "cteni_davka"
        formular = (davka / "cteni_d01_2.json").read_text(encoding="utf-8")
        for tajne in ("tajny", "Tajn"):
            self.assertNotIn(tajne, r.stdout + formular)
        self.assertEqual((davka / "d01.jpg").read_bytes(), b"jpg")
        for n in (1, 2):
            d = json.loads(formular)
            d["pole"] = {"dum": str(n), "vek": "80"}
            d["mimo_vyrez"] = ["datum_umrti"]
            (davka / f"cteni_d01_{n}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        r = self.cteni("porovnej", "pracovni/cteni_davka/cteni_d01_1.json", "pracovni/cteni_davka/cteni_d01_2.json")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("neověřeno, mimo výřez: datum_umrti", r.stdout)
        self.assertIn("Ověřená pole (částečně ověřený zápis): vek", r.stdout)
        self.assertEqual([(x["klic"], x["pole"], x["vyrez"]) for x in self.spory()], [(klic, "dum", f"vyrezy/{klic}.jpg")])
        self.assertIn("celkem 1 sporných polí v 1 zápisech", self.cteni("spory").stdout)

    def test_jen_pole_mimo_vyrez_neni_spor_ani_overeni(self):
        for n in (1, 2):
            (self.p / "pracovni" / f"c{n}.json").write_text(json.dumps(
                {"klic": "lhota_umrti_test_1856", "druh": "Z", "pole": {"vek": "80"}, "mimo_vyrez": ["datum_umrti"]}), encoding="utf-8")
        r = self.cteni("porovnej", "pracovni/c1.json", "pracovni/c2.json")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertNotIn("ověřený. Zapiš", r.stdout)
        self.assertEqual(self.spory(), [])

    def test_kratsi_prepis_a_necitelne_pole_jsou_spor(self):
        r = self.dvojice({"jmeno": "Josef Vzorny vejminkar", "pricina": "zimnice"}, {"jmeno": "Josef Vzorny"},
                         necitelne=("pricina",))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(sorted(x["pole"] for x in self.spory()), ["jmeno", "pricina"])

    def test_prazdne_v_obou_a_jen_otaznik_nejsou_spor(self):
        """Poznámka z bádání 18. 11. 2026: údaj, který zápis nevede (obě čtení prázdná), a hodnota lišící se jen „(?)“."""
        r = self.dvojice({"datum_pohrbu": None, "pricina": "", "dum": "12 (?)", "vek": "80"},
                         {"datum_pohrbu": None, "pricina": "–", "dum": "12", "vek": "80"})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("nevede se", r.stdout)
        self.assertIn("shoda, nejisté", r.stdout)
        self.assertEqual(self.spory(), [])
        r = self.dvojice({"datum_pohrbu": None}, {"datum_pohrbu": "2. 6. 1856"})            # jen v jednom čtení = spor
        self.assertEqual(r.returncode, 1, r.stdout)

    def test_latinske_tvary_a_poradi_jmen_nejsou_spor_prijmeni_ano(self):
        r = self.dvojice({"dite": "Mateg", "otec_jmeno": "Waclaw Vzorny", "matka_jmeno": "Cäcilia",
                          "kmotri": "Joes Vzorny, Catharina Mala"},
                         {"dite": "Matěj", "otec_jmeno": "Vzorny Václav", "matka_jmeno": "Cecilie",
                          "kmotri": "Kateřina Mala; Jan Vzorny"}, druh="N")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.dvojice({"otec_jmeno": "Jan Gvzorny"}, {"otec_jmeno": "Jan Cvzorny"}, druh="N")
        self.assertEqual(r.returncode, 1, r.stdout)
        r = self.dvojice({"zenich_rodice": "Jan a Anna"}, {"zenich_rodice": "Anna a Jan"}, druh="O")
        self.assertEqual(r.returncode, 1, r.stdout)

    def formulare(self, **navic):
        for n, vek in ((1, navic.pop("vek1", "80")), (2, "80")):
            d = {"klic": "lhota_umrti_test_1856", "druh": "Z", "pole": {"vek": vek, **navic.get(f"pole{n}", {})},
                 **navic.get("spolecne", {})}
            (self.p / "pracovni" / f"c{n}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return self.cteni("porovnej", "pracovni/c1.json", "pracovni/c2.json")

    def test_jen_hacky_jsou_nejista_shoda(self):
        r = self.dvojice({"otec_jmeno": "Jan Vzorný"}, {"otec_jmeno": "Jan Vzorny"}, druh="N")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("Nejisté (v datech nech „(?)“ a prob): otec_jmeno", r.stdout)

    def test_porovnej_davku_vezme_prvni_cteni_z_nalezu_a_zapise_denik_jednou(self):
        for n in ("denik.py", "zaznamy_store.py"):
            shutil.copy(TOOLS / n, self.p / "tools" / n)
        (self.p / "data").mkdir()
        (self.p / "vyrezy").mkdir()
        (self.p / "pracovni" / "cteni_prvni").mkdir()
        klice = ["lhota_umrti_a_1856", "lhota_umrti_b_1857"]
        (self.p / "data" / "zaznamy.json").write_text(json.dumps(
            [{"klic": k, "druh": "Z", "svazek": "sv1", "snimek": 3} for k in klice]), encoding="utf-8")
        for k in klice:
            (self.p / "vyrezy" / f"{k}.jpg").write_bytes(b"jpg")
            (self.p / "pracovni" / "cteni_prvni" / f"{k}.json").write_text(
                json.dumps({"klic": k, "druh": "Z", "pole": {"vek": "80"}}), encoding="utf-8")
        self.assertEqual(self.cteni("davka", *klice).returncode, 0)
        davka = self.p / "pracovni" / "cteni_davka"
        for c, vek in (("d01", "80"), ("d02", "30")):
            (davka / f"cteni_{c}_2.json").write_text(json.dumps({"klic": c, "druh": "Z", "pole": {"vek": vek}}), encoding="utf-8")
        for _ in range(2):
            r = self.cteni("porovnej-davku", "--denik", "2026-12-05")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(f"d01 {klice[0]}: ověřený", r.stdout)
        self.assertIn(f"d02 {klice[1]}: neověřený", r.stdout)
        denik = [json.loads(x) for x in (self.p / "data" / "denik.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(z["odkaz"], z["vysledek"]) for z in denik], [(klice[0], "nalezeno"), (klice[1], "částečně")], r.stdout)

    def test_slovni_popis_v_necitelne_nezastavi_porovnani(self):
        r = self.formulare(spolecne={"necitelne": ["pricina – rozmazaná"]})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("beru pricina", r.stdout)
        r = self.formulare(spolecne={"necitelne": ["spodní řádek"]})
        self.assertEqual(r.returncode, 1, r.stdout)                       # nevíme, co se nepřečetlo → neověřit celé
        self.assertIn("nebude ověřený", r.stdout)
        self.assertNotIn("ověřený. Zapiš", r.stdout)

    def test_mimo_vyrez_s_rozporem_v_prectene_casti_je_spor(self):
        mimo = {"mimo_vyrez": ["datum_umrti"]}
        r = self.formulare(spolecne=mimo, pole1={"datum_umrti": "12. 5."}, pole2={"datum_umrti": "13. 5."})
        self.assertEqual([x["pole"] for x in self.spory()], ["datum_umrti"], r.stdout)
        (self.p / "pracovni" / "sporna_cteni.json").unlink()
        r = self.formulare(spolecne=mimo, pole1={"datum_umrti": "12. 5."}, pole2={"datum_umrti": "12. května 1856"})
        self.assertIn("neověřeno, mimo výřez", r.stdout)
        self.assertEqual(self.spory(), [])

    def test_cisla_formularu_se_mezi_davkami_neopakuji(self):
        (self.p / "data").mkdir()
        (self.p / "vyrezy").mkdir()
        klice = ["lhota_umrti_a_1856", "lhota_umrti_b_1857"]
        (self.p / "data" / "zaznamy.json").write_text(json.dumps([{"klic": k, "druh": "Z"} for k in klice]), encoding="utf-8")
        for k in klice:
            (self.p / "vyrezy" / f"{k}.jpg").write_bytes(b"jpg")
        self.assertIn("d01  druh Z", self.cteni("davka", klice[0]).stdout)
        self.assertIn("d02  druh Z", self.cteni("davka", klice[1]).stdout)
        for n in (1, 2):                                                   # starý formulář d01 míří pořád na první zápis
            (self.p / "pracovni" / f"s{n}.json").write_text(json.dumps(
                {"klic": "d01", "druh": "Z", "pole": {"vek": str(n)}}), encoding="utf-8")
        self.cteni("porovnej", "pracovni/s1.json", "pracovni/s2.json")
        self.assertEqual([x["klic"] for x in self.spory()], [klice[0]])

    def test_cizi_pole_a_jiny_zapis_se_odmitnou(self):
        self.assertEqual(self.dvojice({"krestni_jmeno": "Jan"}, {"krestni_jmeno": "Jan"}).returncode, 2)
        self.assertEqual(self.dvojice({"dite": "Jan"}, {"dite": "Jan"}, druh="X").returncode, 2)
        self.assertEqual(self.spory(), [])

    def test_vzor_ma_pevna_pole_druhu(self):
        d = json.loads(self.cteni("vzor", "N").stdout)
        self.assertIn("kmotri", d["pole"])
        self.assertEqual(self.cteni("vzor", "X").returncode, 2)


if __name__ == "__main__":
    unittest.main()
