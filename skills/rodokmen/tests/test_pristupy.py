"""Přístupy k webu (web.json → pristupy, tools/pohled.py): nastavení, pohled od jiné výchozí osoby, oddělení větví,
brána s otisky odpovědí – a hlavně že se odpovědi ani cizí větve nedostanou do webu."""
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import SKILL, TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))
import pohled as ph  # noqa: E402


def ukazka():
    ns = {}
    exec((SKILL / "template" / "ukazka" / "osoby.py").read_text(encoding="utf-8"), ns)
    for name, default in (("SIDE", []), ("LINES", {}), ("ISSUES", []), ("HYPOTEZY", []), ("SAME", {}), ("RODINA", {}),
                          ("PARTNERI", [])):
        ns.setdefault(name, default)
    return ns


class RodyPristupu(unittest.TestCase):
    """Poznámka z bádání 20. 11. 2026: přístup zkopírovaný z jiného kořene měl rody posunuté o generaci a nic to nehlásilo."""
    def test_sedici_rody_bez_upozorneni(self):
        p = {"nazev": "Otcova rodina", "koren": [2], "rody": {"8": ["Novákové z Holic", ""], "13": ["Markovi", ""],
                                                              "15": ["Duškovi", ""]}}
        self.assertEqual(ph.nesedici_rody(ukazka(), p), [])

    def test_posunute_rody_poradi_spravne_cislo(self):
        p = {"nazev": "Otcova rodina", "koren": [2], "rody": {"999": ["Králové", ""], "9": ["Pokorní", ""]}}
        u = ph.nesedici_rody(ukazka(), p)
        self.assertEqual(len(u), 2)
        self.assertIn("číslo 999 v jeho stromu není; příjmení sedí na čísle 12", u[1])
        self.assertIn("na čísle 9 je Barbora Malá; příjmení sedí na čísle 10", u[0])

    def test_nejiste_prijmeni_se_porovna_bez_otazniku(self):
        ns = ukazka()
        n13 = next(k for k, v in ph.pohled(ns, [2])[1].items() if v == 13)
        ns["P"][n13] = dict(ns["P"][n13], n="Johana Marková (?)")
        self.assertEqual(ph.nesedici_rody(ns, {"nazev": "A", "koren": [2], "rody": {"13": ["Markovi", ""]}}), [])
        self.assertEqual(len(ph.nesedici_rody(ns, {"nazev": "A", "koren": [2], "rody": {"13": ["Kolářovi", ""]}})), 1)
        ns["P"][n13] = dict(ns["P"][n13], n="?")
        self.assertEqual(ph.nesedici_rody(ns, {"nazev": "A", "koren": [2], "rody": {"13": ["Kolářovi", ""]}}), [])


class Nastaveni(unittest.TestCase):
    def test_bez_pristupu(self):
        self.assertIsNone(ph.nacti_pristupy({"prihlaseni": {"odpoved": "kovář"}}))

    def test_seznam(self):
        p = ph.nacti_pristupy({"prihlaseni": {"odpoved": "kovář"},
                               "pristupy": [{"nazev": "Matčina rodina", "odpoved": "Eva", "koren": [3]},
                                            {"nazev": "Kmotři", "odpoved": "x"}]})
        self.assertEqual([x["id"] for x in p], ["vse", "matcina-rodina", "kmotri"])
        self.assertEqual([x["texty"] for x in p], [True, False, True])   # bez kořene = vidí všechno i texty
        self.assertEqual([x["prava"]["denik"] for x in p], [True, False, False])   # deník jen správce, dokud ho přístup nemá povolený

    def test_chyby(self):
        for cfg in ({"pristupy": [{"nazev": "A", "odpoved": "Kovář"}, {"nazev": "B", "odpoved": "kovar"}]},   # stejná odpověď
                    {"pristupy": [{"nazev": "A"}]},                                                         # bez odpovědi
                    {"pristupy": [{"nazev": "A", "odpoved": "a"}, {"nazev": "a", "odpoved": "b"}]},           # stejné id
                    {"pristupy": [{"nazev": "A", "odpoved": "a", "koren": 3}]},                             # koren není seznam
                    {"prihlaseni": {"otevreny": True}, "pristupy": [{"nazev": "A", "odpoved": "a"}]}):
            with self.subTest(cfg=cfg), self.assertRaises(SystemExit):
                ph.nacti_pristupy(cfg)

    def test_odkazy_a_prava(self):
        o1, o2 = hashlib.sha256(b"a").hexdigest(), hashlib.sha256(b"b").hexdigest()
        # správce má poznámky, i když je přístup zapíná jen v novém zápisu „prava“
        p = ph.nacti_pristupy({"prihlaseni": {"odpoved": "x"},
                               "pristupy": [{"nazev": "A", "odpoved": "a", "koren": [3], "prava": {"poznamky": True}}]})
        self.assertTrue(p[0]["poznamky"])
        for cfg in ({"pristupy": [{"nazev": "A", "odkazy": [{"id": "p1", "otisk": o1, "zruseno": "2026-01-01"}]}]},   # jen zrušený
                    {"pristupy": [{"nazev": "A", "odkazy": [{"id": "p1", "otisk": o1}]},                          # stejný otisk
                                  {"nazev": "B", "odkazy": [{"id": "p2", "otisk": o1}]}]}):
            with self.subTest(cfg=cfg), self.assertRaises(SystemExit):
                ph.nacti_pristupy(cfg)
        p = ph.nacti_pristupy({"pristupy": [{"nazev": "Włodek", "koren": [3], "odkazy": [{"id": "p1", "otisk": o2}]}]})
        self.assertEqual(p[0]["id"], ph._slug("Włodek"))


class Pohled(unittest.TestCase):
    def setUp(self):
        self.ns = ukazka()

    def jmena(self, nove):
        return {o["n"] for o in list(nove["P"].values()) + list(nove["RODINA"].values())}

    def test_od_matky(self):
        P = self.ns["P"]
        nove, prevod = ph.pohled(self.ns, [3])
        self.assertEqual(nove["P"][1]["n"], P[3]["n"])
        self.assertEqual(nove["P"][2]["n"], P[6]["n"])                 # otec matky = nový č. 2
        self.assertEqual(nove["P"][1]["sex"], "F")
        otcovi = {k for k in P if k >= 8 and bin(k)[3] == "0"}
        self.assertFalse(otcovi & set(prevod))                         # otcova větev od prarodičů otce chybí úplně
        self.assertEqual(prevod[2], "p2")                              # otec jen jako manžel…
        self.assertTrue({4, 5} <= set(prevod))                         # …a jeho rodiče (rodiče partnera, zadání)
        self.assertEqual(nove["RODINA"]["p1"]["otec"], "p2")           # syn: otec manžel, matka výchozí osoba
        self.assertEqual(nove["RODINA"]["p1"]["matka"], 1)
        self.assertEqual(nove["ISSUES"], [])                           # texty o celé rodině skryté
        self.assertTrue(set(nove["_zapisy"]) <= {r for p in list(P.values()) + list(self.ns["RODINA"].values()) for r in p.get("r", [])})

    def test_vychozi_1_nic_nemeni(self):
        nove, _ = ph.pohled(self.ns, [1], texty=True)
        P = self.ns["P"]
        self.assertEqual({k: v["n"] for k, v in nove["P"].items()}, {k: v["n"] for k, v in P.items() if k not in self.ns["SAME"]}
                         | {k: P[k]["n"] for k in self.ns["SAME"] if k in P})
        self.assertEqual(nove["LINES"], self.ns["LINES"])

    def test_od_osoby_z_rodiny_a_vlastni_rody(self):
        nove, _ = ph.pohled(self.ns, ["marie-novakova"], rody={"8": ["Novákové z Holic", "popis"]})
        P = self.ns["P"]
        self.assertEqual(nove["P"][1]["n"], "Marie Nováková")
        self.assertEqual(nove["P"][2]["n"], P[16]["n"])
        self.assertEqual(nove["LINES"][8], ("Novákové z Holic", "popis"))
        _, prevod = ph.pohled(self.ns, ["marie-novakova"])
        self.assertIn(3, prevod)                                       # Eva jako manželka potomka předků ano…
        self.assertTrue({6, 7} <= set(prevod))                          # …její rodiče (rodiče partnera) ano…
        self.assertFalse({k for k in P if k >= 12 and bin(k)[3] == "1"} & set(prevod))  # …další její předci ne

    def test_vice_korenu_sjednoti(self):
        nove, _ = ph.pohled(self.ns, [2, 3])
        P = self.ns["P"]
        jmena = self.jmena(nove)
        self.assertIn(P[4]["n"], jmena)
        self.assertIn(P[6]["n"], jmena)
        self.assertNotIn("otec neuveden", jmena)                       # zástupce není osoba

    def test_neznama_vychozi_osoba(self):
        with self.assertRaises(SystemExit):
            ph.pohled(self.ns, ["neexistuje"])


class ExportPristupu(unittest.TestCase):
    ODPOVEDI = {"vse": "kovář", "matcina-rodina": "Tajná Eva 1955", "marie": "marie-heslo"}

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.p = Path(cls._tmp.name) / "p"
        assert novy_projekt(cls.p, "--ukazka").returncode == 0
        cfg_path = cls.p / "data" / "web.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["prihlaseni"].update(odpoved=cls.ODPOVEDI["vse"], otazka="Rodinná otázka")   # ukázková otázka prozrazuje odpověď
        cfg["pristupy"] = [{"nazev": "Matčina rodina", "odpoved": cls.ODPOVEDI["matcina-rodina"], "koren": [3], "poznamky": True},
                           {"nazev": "Marie", "odpoved": cls.ODPOVEDI["marie"], "koren": ["marie-novakova"]}]
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        cls.seznam = json.loads(spust(cls.p, "export_web.py", "--seznam-pristupu").stdout.strip().splitlines()[-1])
        cls.vystup = spust(cls.p, "export_web.py", "--pristup", "matcina-rodina").stdout
        cls.site = json.loads((cls.p / "web" / "src" / "data" / "site.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_seznam_pristupu(self):
        self.assertEqual(self.seznam, ["vse", "matcina-rodina", "marie"])

    def test_web_pristupu(self):
        lide = self.site["people"]
        self.assertEqual(lide[self.site["root"]]["name"], "Eva Dvořáková")
        self.assertNotIn("Václav Novák", {p["name"] for p in lide.values()})
        self.assertNotIn("pristupy", self.site["config"])
        self.assertEqual((self.p / "web" / "src" / "generated" / "zajimavosti.md").read_text(encoding="utf-8"), "")

    def test_odpovedi_nikde_ve_webu(self):
        web = self.p / "web"
        for f in [*(web / "src").rglob("*"), *(web / "public").rglob("*"), web / "nginx.conf",
                  web / "netlify" / "edge-functions" / "brana.js", web / "netlify" / "functions" / "poznamky.mjs"]:
            if f.is_file() and f.suffix in (".json", ".md", ".svg", ".html", ".js", ".conf"):
                t = f.read_text(encoding="utf-8", errors="ignore").lower()
                for o in self.ODPOVEDI.values():
                    self.assertNotIn(o.lower(), t, f"odpověď je v {f}")

    def test_brana_ma_otisky_vsech_pristupu(self):
        brana = (self.p / "web" / "netlify" / "edge-functions" / "brana.js").read_text(encoding="utf-8")
        nginx = (self.p / "web" / "nginx.conf").read_text(encoding="utf-8")
        for pid, odpoved in self.ODPOVEDI.items():
            otisk = hashlib.sha256(("rodokmen:" + ph.norm_odpoved(odpoved)).encode()).hexdigest()
            self.assertIn(f'"{otisk}": "{pid}"', brana)
            self.assertIn(f'"{otisk}" "{pid}";', nginx)
        self.assertIn("location ^~ /_p/", nginx)                       # cizí verze nejdou otevřít přímo

    def test_poznamky_podle_pristupu(self):
        self.assertTrue(self.site["config"]["poznamky"])               # matčina rodina má poznámky zapnuté
        fce = (self.p / "web" / "netlify" / "functions" / "poznamky.mjs").read_text(encoding="utf-8")
        mapa = json.loads(fce.split("const PRISTUPY = ", 1)[1].split(";", 1)[0])
        self.assertEqual({v["id"]: v["poznamky"] for v in mapa.values()},
                         {"vse": True, "matcina-rodina": True, "marie": False})   # správce („vse“) vidí přehled
        spust(self.p, "export_web.py", "--pristup", "marie")
        site = json.loads((self.p / "web" / "src" / "data" / "site.json").read_text(encoding="utf-8"))
        self.assertFalse(site["config"]["poznamky"])


class PrehledPristupu(unittest.TestCase):
    """tools/pristupy.py: kdo co vidí (pomůcka k testům přístupů)."""

    def test_souhrn_a_detail(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            cfg_path = p / "data" / "web.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["prihlaseni"]["odpoved"] = "spravce"
            cfg["pristupy"] = [{"nazev": "Matka", "koren": [3], "odkazy": [{"id": "p1", "jmeno": "X",
                                "otisk": hashlib.sha256(b"k").hexdigest()}], "prava": {"soukrome": True}}]
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            out = spust(p, "pristupy.py").stdout
            self.assertIn("== matka (Matka) – vstup: odkazy 1; práva: soukrome", out)
            self.assertRegex(out, r"osob: \d+ \(přímá linie \d+, rozšířená \d+, vlastní větev \d+\)")
            self.assertIn("-- Přímá linie:", spust(p, "pristupy.py", "matka").stdout)



class KontrolaSoukromi(unittest.TestCase):
    """kontrola.py: tvar souhlasu žijícího a značky soukromého údaje (soukromi.md)."""

    def test_spatny_souhlas_a_znacka(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            with open(p / "data" / "osoby.py", "a", encoding="utf-8") as f:
                f.write('\nP[3]["souhlas"] = {"kdo": "Eva"}\nP[2]["souhlas"] = {"kdo": "J", "datum": "2026-11-10", "rozsah": ["vse"]}\n'
                        'P[6]["f"].append("(soukrome) rozvod")\nP[7]["f"].append("(soukromé) v pořádku")\n')
            r = spust(p, "kontrola.py", check=False)
            out = r.stdout + r.stderr
            self.assertIn("osoba 3 (Eva Dvořáková): souhlas musí mít kdo a datum", out)
            self.assertIn("osoba 2 (Josef Novák): souhlas – rozsah zná jen", out)
            self.assertIn("soukromý údaj piš přesně", out)
            self.assertNotIn("v pořádku“ se jinak", out)



class SoukromiMimoOsoby(unittest.TestCase):
    """Skrytá osoba neprozradí nic ani přes zápisy, časovou osu, rodinu (sňatek) nebo boční příbuzné (recenze fáze 2)."""

    def test_bez_prava(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            with open(p / "data" / "osoby.py", "a", encoding="utf-8") as f:
                f.write('\nP[10]["soukrome"] = True\nP[3]["f"][0] = "* 17. 8. 1955 Chrudim"\n'
                        'P[3]["souhlas"] = {"kdo": "Eva", "datum": "2026-11-10"}\n'
                        'SIDE.append({"k": 10, "n": "Bratr Testovací", "t": "TAJNE-SIDE", "v": "bratr"})\n'
                        'SIDE.append({"k": 12, "n": "Dítě Testovací", "y": "* 2010", "t": "TAJNE-ZIVE-SIDE", "v": "dcera"})\n')
            cfg_path = p / "data" / "web.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["prihlaseni"]["odpoved"] = "spravce"
            cfg["pristupy"] = [{"nazev": "Bez", "odpoved": "a", "koren": [1]}]
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            site_json = p / "web" / "src" / "data" / "site.json"
            zapisy_krale = lambda s: [r["key"] for r in s["records"] if "vaclav_kral" in r["key"]]   # noqa: E731

            spust(p, "export_web.py")                                    # správce: vše (Eva má souhlas)
            s = json.loads(site_json.read_text(encoding="utf-8"))
            self.assertTrue(zapisy_krale(s))
            self.assertIn("TAJNE-SIDE", site_json.read_text(encoding="utf-8"))
            self.assertNotIn("TAJNE-ZIVE-SIDE", site_json.read_text(encoding="utf-8"))   # žijící v SIDE nikdy

            spust(p, "export_web.py", "--pristup", "bez")
            raw = site_json.read_text(encoding="utf-8")
            s = json.loads(raw)
            self.assertEqual(zapisy_krale(s), [])                       # zápisy soukromé osoby pryč
            self.assertNotIn("TAJNE-SIDE", raw)
            self.assertNotIn("TAJNE-ZIVE-SIDE", raw)
            eva = next(r for r in s["timeline"]["rows"] if r["name"] == "Eva Dvořáková")
            self.assertEqual((eva["birth"]["from"], eva["birth"]["to"], eva["birth"]["text"]), (1955, 1955, "1955"))
            rodina = next(f for f in s["families"].values() if (f.get("father") or "").startswith("vaclav-kral"))
            self.assertEqual(rodina["marriage"], [])                    # sňatek ani z údajů manželky
            kral = next(x for x in s["people"].values() if x["name"] == "Václav Král")
            self.assertEqual((kral["facts"], kral["side"], kral["docs"], kral["note"]), ([], [], [], "Údaje jsou soukromé."))

            # správce (přístup vse ve webu s přístupy) vidí vše, i žijící bez souhlasu a soukromé
            spust(p, "export_web.py", "--pristup", "vse")
            raw = site_json.read_text(encoding="utf-8")
            s = json.loads(raw)
            self.assertTrue(zapisy_krale(s))
            self.assertIn("TAJNE-ZIVE-SIDE", raw)
            petr = next(x for x in s["people"].values() if x["name"] == "Petr Novák")   # žijící bez souhlasu
            self.assertTrue(petr["facts"])



class ZastaraleAdresy(unittest.TestCase):
    """Odkaz s adresou bez roku (adresa se změnila doplněním roku): u viditelné osoby jen nefunkční odkaz s návrhem,
    u osoby mimo přístup dál chyba – text by prozradil jméno."""

    def test_viditelna_osoba_varovani_skryta_chyba(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            cfg_path = p / "data" / "web.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["prihlaseni"]["odpoved"] = "spravce"
            cfg["pristupy"] = [{"nazev": "Otec", "odpoved": "a", "koren": [2], "prava": {"texty": True}},
                               {"nazev": "Matka", "odpoved": "b", "koren": [3]}]
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            spust(p, "export_web.py")
            site = p / "web" / "src" / "data" / "site.json"
            lide = json.loads(site.read_text(encoding="utf-8"))["people"]
            adresa = {x["k"]: s for s, x in lide.items() if isinstance(x.get("k"), int)}
            oz = p / "data" / "otazky_pro_rodinu.md"
            puvodni = oz.read_text(encoding="utf-8")
            for k, kod, hlaska in ((4, 0, "POZOR: nefunkční odkaz"), (6, 1, "CHYBA: přístup otec")):
                stara = re.sub(r"-\d{4}$", "", adresa[k])
                self.assertNotEqual(stara, adresa[k])
                oz.write_text(puvodni.replace("## Dokumenty doma\n",
                                              f"## Dokumenty doma\n- Viz [x](/osoba/{stara}/).\n", 1), encoding="utf-8")
                r = spust(p, "export_web.py", "--pristup", "otec", check=False)
                self.assertEqual(r.returncode, kod, r.stdout + r.stderr)
                self.assertIn(f"{hlaska}", r.stdout)
                self.assertIn("adresa neexistuje, správně asi", r.stdout)
                self.assertIn(f"/osoba/{adresa[k]}/", r.stdout)


class RodyRecenze(unittest.TestCase):
    """Fáze 3 (recenze): pokračování odrážky cizího rodu, odkaz v úvodu jiného přístupu, překlep v odkazu."""

    def test_odrazka_uvod_preklep(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            oz = p / "data" / "otazky_pro_rodinu.md"
            oz.write_text(oz.read_text(encoding="utf-8").replace(
                "## Dokumenty doma\n", "## Dokumenty doma\n- Otázka dvanáctky <!-- rody: 12 -->\n\n"
                "  Pokračování TAJNE_DVORAK.\n- Překlep [x](/osoba/qqq-neexistuje/).\n", 1), encoding="utf-8")
            cfg_path = p / "data" / "web.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["prihlaseni"]["odpoved"] = "spravce"
            cfg["pristupy"] = [{"nazev": "Otec", "odpoved": "a", "koren": [2], "prava": {"texty": True}},
                               {"nazev": "Matka", "odpoved": "b", "koren": [3],
                                "uvod": {"odstavce": ["Viz [děda](/osoba/antonin-dvorak-1899/)."]}}]
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            r = spust(p, "export_web.py", "--pristup", "otec", check=False)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)          # úvod matky na web otce nejde
            self.assertIn("POZOR: nefunkční odkaz /osoba/qqq-neexistuje/", r.stdout)   # překlep jen varování
            otazky = (p / "web" / "src" / "generated" / "otazky.md").read_text(encoding="utf-8")
            self.assertNotIn("TAJNE_DVORAK", otazky)
            self.assertNotIn("Otázka dvanáctky", otazky)
            self.assertIn("Překlep", otazky)



def _magick():
    sys.path.insert(0, str(TOOLS))
    import obraz
    try:
        return obraz.magick()
    except SystemExit:
        return None


@unittest.skipUnless(_magick(), "chybí ImageMagick")
class DokladyRC(unittest.TestCase):
    """Fáze 4: doklad s rodným číslem žijícího až po úmrtním listu / začernění, přidělení přístupům, soukromý doklad."""

    def test_doklady(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            docs = [{"img": "d_rc", "popis": "rodný list Evy", "osoby": [3], "rc": [3]},
                    {"img": "d_rc_umrti", "popis": "oddací list", "osoby": [6], "rc": [6]},
                    {"img": "d_umrtni", "popis": "úmrtní list", "osoby": [6], "druh": "umrtni_list", "rc": []},
                    {"img": "d_rc_bez", "popis": "oddací list bez úmrtního", "osoby": [4], "rc": [4]},
                    {"img": "d_zacern", "popis": "rodný list Evy začerněný", "osoby": [3], "rc": [3]},
                    {"img": "d_vetve", "popis": "parte", "osoby": [4, 12]},
                    {"img": "d_prid", "popis": "parte přidělené", "osoby": [4, 12], "pristupy": ["otec"]},
                    {"img": "d_souk", "popis": "soukromé foto", "osoby": [8], "soukrome": True}]
            for d in docs:
                for sl in ("vyrezy", "zdroje"):
                    subprocess.run([_magick(), "-size", "200x100", "xc:white", str(p / sl / (d["img"] + ".jpg"))], check=True)
            (p / "data" / "dokumenty.json").write_text(json.dumps(docs, ensure_ascii=False), encoding="utf-8")
            with open(p / "data" / "osoby.py", "a", encoding="utf-8") as f:   # Eva souhlasí i s doklady
                f.write('\nP[3]["souhlas"] = {"kdo": "Eva", "datum": "2026-11-10"}\n')
            cfg_path = p / "data" / "web.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["prihlaseni"]["odpoved"] = "spravce"
            cfg["pristupy"] = [{"nazev": "Otec", "odpoved": "a", "koren": [2], "prava": {"soukrome": True}},
                               {"nazev": "Deda", "odpoved": "b", "koren": [4], "prava": {"soukrome": True}}]
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            r = spust(p, "vyrez.py", "--zacernit", "d_zacern", "0.1,0.1,0.5,0.3", "--osoby", "3")
            self.assertIn("začerněno", r.stdout)
            self.assertEqual(json.loads((p / "data" / "dokumenty.json").read_text(encoding="utf-8"))[4]["zacerneno"], [3])

            def docs_site(*a):
                out = spust(p, "export_web.py", *a).stdout
                site = json.loads((p / "web" / "src" / "data" / "site.json").read_text(encoding="utf-8"))
                return {d["img"] for d in site["docs"]}, out
            vse, out = docs_site("--pristup", "vse")
            self.assertEqual(vse, {"d_rc_umrti", "d_umrtni", "d_zacern", "d_vetve", "d_prid", "d_souk"})
            self.assertIn("se nezveřejní: d_rc, d_rc_bez", out)               # RČ živé Evy, RČ bez úmrtního listu
            otec, _ = docs_site("--pristup", "otec")                         # vidí 4, 6 (rodiče partnerky), ne 12
            self.assertEqual(otec, {"d_rc_umrti", "d_umrtni", "d_zacern", "d_prid"})
            deda, _ = docs_site("--pristup", "deda")                         # kořen 4: 8 předek, ne vlastní větev
            self.assertNotIn("d_souk", deda)
            self.assertNotIn("d_prid", deda)

            # doklad s RČ dřív na webu: obrázek z public/ zmizí i na webu bez přístupů
            self.assertFalse((p / "web" / "public" / "img" / "d_rc.jpg").exists())
            (p / "web" / "public" / "img" / "d_rc.jpg").write_bytes(b"stary")
            spust(p, "export_web.py")
            self.assertFalse((p / "web" / "public" / "img" / "d_rc.jpg").exists())
            # nový výřez téhož klíče začernění nakreslí znovu (oblasti jsou v dokumenty.json → zacerneni)
            src = Path(tmp) / "sken.jpg"
            subprocess.run([_magick(), "-size", "200x100", "xc:white", str(src)], check=True)
            r = spust(p, "vyrez.py", str(src), "d_zacern")
            self.assertIn("znovu začerněno", r.stdout)
            px = subprocess.run([_magick(), str(p / "zdroje" / "d_zacern.jpg"), "-format", "%[pixel:p{50,15}]", "info:"],
                                capture_output=True, text=True).stdout
            self.assertIn("(0", px.replace(" ", "") if "srgb" in px else px)   # černý bod v začerněné oblasti
            # zacerneno bez zaznamenaných oblastí neplatí (ručně dopsané)
            dd = json.loads((p / "data" / "dokumenty.json").read_text(encoding="utf-8"))
            dd[0]["zacerneno"] = [3]
            (p / "data" / "dokumenty.json").write_text(json.dumps(dd, ensure_ascii=False), encoding="utf-8")
            self.assertNotIn("d_rc", docs_site("--pristup", "vse")[0])



class AdresyOsob(unittest.TestCase):
    """Adresa stránky osoby je stejná ve všech verzích webu (odkazy v textech), i u stejnojmenných osob."""

    def test_stejne_adresy(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ukazka"
            self.assertEqual(novy_projekt(p, "--ukazka").returncode, 0)
            with open(p / "data" / "osoby.py", "a", encoding="utf-8") as f:   # dva stejnojmenní předci bez roku
                f.write('\nP[24]["n"] = P[12]["n"]\nP[24]["y"] = ""\nP[12]["y"] = ""\n')
            cfg_path = p / "data" / "web.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["prihlaseni"]["odpoved"] = "spravce"
            cfg["pristupy"] = [{"nazev": "Matka", "odpoved": "b", "koren": [3]}]
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
            site_json = p / "web" / "src" / "data" / "site.json"
            spust(p, "export_web.py")
            spravce = {s: o["name"] for s, o in json.loads(site_json.read_text(encoding="utf-8"))["people"].items()}
            spust(p, "export_web.py", "--pristup", "matka")
            matka = {s: o["name"] for s, o in json.loads(site_json.read_text(encoding="utf-8"))["people"].items()}
            self.assertTrue(set(matka) <= set(spravce), set(matka) - set(spravce))
            self.assertTrue(all(spravce[s] == n for s, n in matka.items()))
            self.assertEqual(sum(1 for n in matka.values() if n == spravce.get("antonin-dvorak")), 2)


class SdileneObrazky(unittest.TestCase):
    """Obrázky webu s přístupy jsou na serveru jednou (dist/_o/), brána pustí přístupu jen jeho klíče."""

    ODPOVEDI = {"vse": "kovář", "matcina-rodina": "Tajná Eva 1955", "marie": "marie-heslo"}

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.p = Path(cls._tmp.name) / "p"
        assert novy_projekt(cls.p, "--ukazka").returncode == 0
        cfg_path = cls.p / "data" / "web.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        cfg["prihlaseni"].update(odpoved=cls.ODPOVEDI["vse"], otazka="Rodinná otázka")
        cfg["pristupy"] = [{"nazev": "Matčina rodina", "odpoved": cls.ODPOVEDI["matcina-rodina"], "koren": [3]},
                           {"nazev": "Marie", "odpoved": cls.ODPOVEDI["marie"], "koren": ["marie-novakova"]}]
        cfg_path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        cls.seznamy = cls.p / "pracovni" / ".web_obrazky" / "pristupy"
        for pid in ("vse", "matcina-rodina", "marie"):
            r = spust(cls.p, "export_web.py", "--pristup", pid, "--sdilene-obrazky")
            assert r.returncode == 0, r.stderr + r.stdout
        cls.dist = cls.p / "web" / "dist" / "_o"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def seznam(self, pid):
        return json.loads((self.seznamy / f"{pid}.json").read_text(encoding="utf-8"))

    def test_verze_pristupu_obrazky_nema_seznam_ano(self):
        public = self.p / "web" / "public"
        spust(self.p, "export_web.py", "--pristup", "matcina-rodina", "--sdilene-obrazky")   # uklidí i obrázky z dřívějšího náhledu
        self.assertEqual(list((public / "img").glob("*.jpg")) if (public / "img").exists() else [], [])
        self.assertEqual(list((public / "zdroje").glob("*.jpg")) if (public / "zdroje").exists() else [], [])
        vse, matka = self.seznam("vse"), self.seznam("matcina-rodina")
        self.assertTrue(vse)
        self.assertLessEqual(set(matka), set(vse))

    def test_obrazky_do_dist_jednou(self):
        r = spust(self.p, "export_web.py", "--obrazky-do", str(self.dist))
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        union = set(self.seznam("vse")) | set(self.seznam("matcina-rodina")) | set(self.seznam("marie"))
        self.assertEqual({f.stem for f in (self.dist / "img").glob("*.jpg")}, union)   # každý klíč jednou, ne podle přístupů
        self.assertTrue({f.stem for f in (self.dist / "zdroje").glob("*.jpg")} <= union)
        # malý náhled dokumentu je v seznamu přístupu jako samostatný klíč, takže ho brána pustí jen s celým obrázkem
        nahledy = {k for k in union if k.endswith(".nahled")}
        self.assertTrue(nahledy)
        for pristup in ("vse", "matcina-rodina", "marie"):
            s = set(self.seznam(pristup))
            self.assertEqual({k for k in nahledy if k in s}, {k for k in nahledy if k.removesuffix(".nahled") in s}, pristup)

    def test_brana_a_nginx_znaji_obrazky_pristupu(self):
        spust(self.p, "export_web.py")
        brana = (self.p / "web" / "netlify" / "edge-functions" / "brana.js").read_text(encoding="utf-8")
        nginx = (self.p / "web" / "nginx.conf").read_text(encoding="utf-8")
        self.assertNotIn("{{", brana)
        self.assertNotIn("{{", nginx)
        obr = json.loads(re.search(r"const OBRAZKY = (\{.*?\});", brana).group(1))
        self.assertEqual(set(obr["pristupy"]), {"vse", "matcina-rodina", "marie"})
        for pid in obr["pristupy"]:
            self.assertEqual([obr["klice"][i] for i in obr["pristupy"][pid]], self.seznam(pid))
        vse, matka = self.seznam("vse"), self.seznam("matcina-rodina")
        self.assertTrue(vse)
        self.assertLess(set(matka), set(vse))           # větev matky má v ukázce jen jedno vysvědčení
        for druh in ("img", "zdroje"):
            for klic in vse:
                self.assertIn(f'"vse:/{druh}/{klic}.jpg" 1;', nginx)
                (self.assertIn if klic in matka else self.assertNotIn)(f'"matcina-rodina:/{druh}/{klic}.jpg"', nginx)
        self.assertIn("location ^~ /_o/", nginx)
        self.assertIn("default 0;", nginx[nginx.index("$obrazek_povolen"):])

    def test_chybejici_seznam_je_hlasen_a_nic_nepusti(self):
        soubor = self.seznamy / "marie.json"
        zaloha = soubor.read_bytes()
        soubor.unlink()
        try:
            r = spust(self.p, "export_web.py")
            self.assertIn("chybí seznam obrázků přístupu „marie“", r.stdout)
            self.assertNotIn('"marie:/img/', (self.p / "web" / "nginx.conf").read_text(encoding="utf-8"))
        finally:
            soubor.write_bytes(zaloha)
            spust(self.p, "export_web.py")

    def test_nahled_jednoho_pristupu_dava_obrazky_do_webu(self):
        spust(self.p, "export_web.py", "--pristup", "matcina-rodina")   # bez --sdilene-obrazky (npm run nahled)
        self.assertEqual({f.stem for f in (self.p / "web" / "public" / "img").glob("*.jpg")}, set(self.seznam("matcina-rodina")))


if __name__ == "__main__":
    unittest.main()
