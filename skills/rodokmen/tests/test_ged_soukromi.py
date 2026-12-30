"""Ochrana žijících: osoba známá jen podle křtu a texty v exportu GEDCOM, které jmenují někoho, kdo může žít. Údaje jsou vymyšlené."""
import datetime
import json
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import export_web as ew  # noqa: E402
import ged_export as ge  # noqa: E402
from pomocne import novy_projekt, spust  # noqa: E402

LETOS = datetime.date.today().year


class Krest(unittest.TestCase):
    def test_zijici_podle_krtu(self):
        r = LETOS - 60
        for ceka, y, fakty in ((True, "", [f"křest {r} Holice"]), (True, "", [f"pokřtěna 3. 4. {r} Holice"]), (True, "", [f"narozen {r} Holice"]),
                               (True, "", ["* Holice", f"křest {r}"]), (False, "", [f"křest syna {r}"]), (False, "", ["křest 1820 Holice"]),
                               (False, "", [f"křest {r} Holice", f"† {r + 20} Holice"]), (False, "1820–1890", [f"křest vnuka {r}"]),
                               (True, f"* {r}", [f"zemřel jí manžel {r + 40}"])):
            with self.subTest(y=y, fakty=fakty):
                self.assertIs(ew.zijici(y, "", fakty), ceka)


class Text(unittest.TestCase):
    def e(self, *jmena, living=False):
        e = ge.Export(living=living)
        e.skryta_jmena, e.jmenovci, e.recs, e.docs = list(jmena), [], {}, []
        return e

    def test_kdo_udaj_poskytl(self):
        for t in ("údaj poskytl Ivo Nový", "podle vnučky Evy byl kovář", "sdělila p. Eva Nová", "Eva Nová vyprávěla o mlýnu"):
            with self.subTest(t=t):
                self.assertEqual(self.e().verejny(t), "")
        for t in ("kovář v Holicích", "údaj z matriky", "podle zápisu v Holicích", "pamětní kniha Holic"):
            with self.subTest(t=t):
                self.assertEqual(self.e().verejny(t), t)
        self.assertEqual(self.e().verejny("kovář v Holicích (údaj poskytla Eva Nová), rychtář"), "kovář v Holicích, rychtář")

    def test_jmeno_zijiciho(self):
        e = self.e("Karel Novák", "Eva Malá (Nováková)")
        for t in ("dědeček Karla Nováka", "pes Evy Novákové", "dům po Evě Malé"):
            with self.subTest(t=t):
                self.assertEqual(e.verejny(t), "")
        self.assertEqual(e.verejny("bratr Karel, švagr Jana Nováka"), "bratr Karel, švagr Jana Nováka")
        self.assertEqual(e.verejny("kmotr Karel Novák", 1820), "kmotr Karel Novák")   # dobové jméno ve starém zápisu
        self.assertEqual(e.verejny(f"zápis v roce {LETOS - 1} našel Karel Novák", 1820), "")
        self.assertEqual(e.verejny("Křest, opsal Karel Novák", 1820), "")   # dnešní dodatek starého zápisu
        e.jmenovci = ["Jan Novák"]   # jmenuje se tak i zemřelý předek
        self.assertEqual(e.verejny("bratranec Jana Nováka"), "bratranec Jana Nováka")
        self.assertEqual(e.verejny("Jan Novák dosud žije."), "")
        self.assertEqual(self.e(living=True).verejny("údaj poskytl Ivo Nový"), "údaj poskytl Ivo Nový")

    def test_cely_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "p"
            r = novy_projekt(p)
            self.assertEqual(r.returncode, 0, r.stderr)
            (p / "data" / "osoby.py").write_text(f'''P = {{1: dict(n="Petr Novák", y="* {LETOS - 40}", st="fam", f=[]),
 2: dict(n="Jan Novák", y="{LETOS - 70}–{LETOS - 1}", st="fam", f=[]), 4: dict(n="Josef Novák", y="{LETOS - 160}–{LETOS - 110}", st="doc", f=["* {LETOS - 160} Holice", "kovář, dům má dnes Žofie Bílá"], note="Údaj poskytla Žofie Bílá."),
 8: dict(n="Karel Novák", y="1820–1880", st="doc", f=["* 1820 Holice", "rychtář v Holicích", "× 1845 Holice, Anna Stará (kostel sv. Víta)"], note="Zakladatel rodu."),
 9: dict(n="Anna Stará", y="1825–1890", st="doc", f=["* 1825 Holice (údaj poskytl Kvido)", "× 1845 Holice, Karel Novák (vyprávěla Zora)"], note="Pramen: podle vnučky Zory.")}}
RODINA = {{"zofie": dict(n="Žofie Bílá", y="* {LETOS - 30}", otec=2, st="fam")}}
LINES, SIDE, SAME, ISSUES, HYPOTEZY = {{}}, [], {{}}, [], []
''', encoding="utf-8")
            spust(p, "ged_export.py", "--bez-obrazku")
            ged = (p / "pracovni" / "rodokmen.ged").read_text(encoding="utf-8-sig")
            for x in ("Bíl", "Kvido", "Zor"):
                self.assertNotIn(x, ged)
            self.assertIn("kostel sv. Víta", ged)
            self.assertIn("Zakladatel rodu.", ged)
            self.assertIn("rychtář v Holicích", ged)

    def test_jmeno_v_zadnem_poli(self):
        """Jméno žijícího v každém volném poli: v GEDCOM ani ve jménech obrázků není; dobová jména starého zápisu zůstanou."""
        kdo = "Ivana Vlnová"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "p"
            self.assertEqual(novy_projekt(p).returncode, 0)
            data = p / "data"
            (data / "osoby.py").write_text(f'''P = {{1: dict(n="Ivo Nový", y="* {LETOS - 35}", st="fam", f=[]),
 2: dict(n="Petr Nový", y="1850–1910", st="popsala Ivana Vlnová", f=["* 1850 Holice Ivana Vlnová", "kovář", "rychtář, dědeček Ivany Vlnové",
         "† 1910 Holice čp. 5 (příčina: mrtvice, ví Ivana Vlnová)"], r=["krest_1850", "ivana_vlnova_vypis"], note="V albumu s Martinem Kovářem."),
 4: dict(n="Vít Dávný", y="1800–1860", st="doc", f=["* 1800 Holice"], r=["krest_1800"], note="Vít Dávný dosud žije.")}}
RODINA = {{"a": dict(n="Ivana Vlnová", y="* {LETOS - 40}", otec=2), "b": dict(n="Martin Kovář", otec=1), "c": dict(n="Vít Dávný", y="* {LETOS - 20}", otec=2),
          "d": dict(n="Ota Starý", y="* {LETOS - 20}", otec=2)}}
SIDE = [dict(k=2, n="Karel Nový (1855–1900), podle Ivany Vlnové", t="bratr"), dict(k=2, n="Jiří Nový (1857–1901)", t="bratr, předek Ivany Vlnové")]
LINES, SAME, ISSUES, HYPOTEZY = {{}}, {{}}, [], []
''', encoding="utf-8")
            for jmeno, obsah in {
                "zaznamy.json": [
                    dict(klic="krest_1850", svazek="s9", snimek="1 (opsala Ivana Vlnová)", druh="N", datum="1850", nazev=f"Křest, četla {kdo}",
                         shrnuti="Kmotr Ota Starý, kovář.", odkaz=f"https://example.invalid/#četla {kdo}"),
                    dict(klic="ivana_vlnova_vypis", svazek="s9", snimek=2, druh="O", datum="", nazev="Výpis", odkaz="https://example.invalid/Ivana%20Vlnov%C3%A1"),
                    dict(klic="krest_1800", svazek="s9", snimek=4, druh="N", datum="1800", nazev="Křest Víta")],
                "prepisy.json": {"krest_1850": dict(orig=f"Křtěn Petr, kmotr Ota Starý.\nRukopis přepsala {kdo}.", cs=f"Pokřtěn Petr.\nČtení ověřila {kdo}."),
                                 "krest_1800": dict(orig=f"Svědkem byl Vít Dávný.\nPřepsala v roce {LETOS - 1}:\n{kdo}")},
                "svazky.json": {"s9": dict(svazek=f"Sbírka, sign. {kdo}", archiv="Archiv Ivany Vlnové", popis=f"Nalezla {kdo}.", portal=kdo, url=f"https://example.invalid/{kdo}")},
                "dokumenty.json": [dict(img="foto_ivana_vlnova", osoby=[2])],
            }.items():
                (data / jmeno).write_text(json.dumps(obsah, ensure_ascii=False), encoding="utf-8")
            (p / "vyrezy").mkdir(exist_ok=True)
            for klic in ("foto_ivana_vlnova", "krest_1850", "ivana_vlnova_vypis"):
                (p / "vyrezy" / f"{klic}.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            for volby in ((), ("--zijici",)):
                spust(p, "ged_export.py", "--prepsat", *volby)
                with zipfile.ZipFile(p / "pracovni" / "rodokmen.zip") as z:
                    ged, soubory = z.read("rodokmen.ged").decode("utf-8-sig"), z.namelist()
                ven = [r for r in ged.splitlines() + soubory if re.search(r"(?i)vlnov|martin|dosud", r)]
                self.assertEqual(bool(ven), bool(volby), ven)
                self.assertEqual(sum(s.startswith("media/") for s in soubory), 3, soubory)
                for x in ("Kmotr Ota Starý, kovář.", "kmotr Ota Starý.", "Pokřtěn Petr.", "Svědkem byl Vít Dávný.", "1 OCCU kovář", "Jiří Nový", "snímek 1"):
                    self.assertIn(x, ged)


if __name__ == "__main__":
    unittest.main()
