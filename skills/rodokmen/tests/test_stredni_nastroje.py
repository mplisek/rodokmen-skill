"""Vylepšení z poznámek projektu (prosinec 2026): role rodičů v návrhu účastníků, podmíněné části příběhu, velikost STAV.md,
klávesa v prohlížeči a výběr úkolů podle velikosti. Bez sítě, vymyšlená data."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS, novy_projekt, spust  # noqa: E402

sys.path.insert(0, str(TOOLS))
import prohlizec  # noqa: E402
import rejstrik  # noqa: E402
import ucastnici  # noqa: E402


class NavrhRoli(unittest.TestCase):
    """8 Jan Vzorný, otec 16 téhož jména, matka 17, děd 32; sestra předka v P není."""
    P = {8: dict(n="Jan Vzorný", y="* 1850", f=["* 3. 5. 1850 Lhota", "× 1875 Lhota, Anna"]), 9: dict(n="Anna Ukázková", y="* 1855"),
         16: dict(n="Jan Vzorný", y="1820–1890", f=["* 1820 Lhota", "děti: Marie 1848 († 1849)", "† 1890 Lhota"]),
         17: dict(n="Marie Malá", y="* 1825"), 32: dict(n="Josef Vzorný", y="* 1790")}

    def role(self, druh, nazev, datum, *osoby):
        P = {k: dict(v, r=["z"] if k in osoby else []) for k, v in self.P.items()}
        n = ucastnici.navrh({"P": P, "RODINA": {}, "SAME": {}}, [{"klic": "z", "druh": druh, "nazev": nazev, "datum": datum}])
        return {int(x["osoba"]): x["role"] for x in n["z"]["ucastnici"]}

    def test_krest_predka(self):
        self.assertEqual(self.role("N", "Křest Jana Vzorného 1850", "3. 5. 1850", 8, 16, 17, 32),
                         {8: "křtěnec", 16: "otec", 17: "matka", 32: "prarodič"})

    def test_krest_a_umrti_sourozence_mimo_rodokmen(self):
        self.assertEqual(self.role("N", "Křest Marie Vzorné, dcery Jana Vzorného", "1848", 16, 17, 32), {16: "otec", 17: "matka", 32: "prarodič"})
        self.assertEqual(self.role("Z", "Úmrtí Marie Vzorné, dcery Jana Vzorného", "1849", 16, 17), {16: "otec", 17: "matka"})   # † dítěte ve faktu otce

    def test_umrti_predka_a_vdova(self):
        self.assertEqual(self.role("Z", "Úmrtí Jana Vzorného", "1890", 16, 17), {16: "zemřelý", 17: None})

    def test_snatek_a_scitani(self):
        self.assertEqual(self.role("O", "Sňatek Jana Vzorného", "1875", 8, 16, 32), {8: "ženich", 16: "jiné", 32: "jiné"})
        self.assertEqual(self.role("S", "Sčítání Lhota čp. 5", "1857", 16, 17), {16: "jiné", 17: "jiné"})


class Ukoly(unittest.TestCase):
    TEXT = ("# Plán\n\nLegenda: [XS] malé.\n\n## Křty\n\n- [XS] 8 – přečíst znovu\n  pokračování\n- [M] 16 – kniha\n\n"
            "## Jiné\n\n- [?] zeptat se\n- bez značky\n- [XS] 9 – výřez\n")

    def ukoly(self, vyber=""):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "data").mkdir()
            (Path(d) / "data" / "ukoly.md").write_text(self.TEXT, encoding="utf-8")
            out = io.StringIO()
            with mock.patch.object(rejstrik, "ROOT", d), redirect_stdout(out):
                rejstrik.main(["ukoly", *([vyber] if vyber else [])])
            return out.getvalue()

    def test_pocty_a_vyber(self):
        self.assertEqual(self.ukoly().strip(), "5 úkolů: XS 2, M 1, ? 1, bez 1")
        self.assertEqual(self.ukoly("xs").splitlines(), ["## Křty", "- ř. 7 [XS] 8 – přečíst znovu pokračování", "## Jiné", "- ř. 15 [XS] 9 – výřez"])
        self.assertIn("bez značky", self.ukoly("bez"))
        self.assertIn("žádný úkol", self.ukoly("XL"))
        with self.assertRaises(SystemExit):
            self.ukoly("XXL")

    def test_sablona_nema_falesne_ukoly(self):
        self.TEXT = (TOOLS.parent / "template" / "data" / "ukoly.md").read_text(encoding="utf-8")
        self.assertTrue(self.ukoly().startswith("0 úkolů"), self.ukoly())


class Klavesa(unittest.TestCase):
    def test_stiskne_povolenou(self):
        page = mock.MagicMock(url="https://www.familysearch.org/x")
        page.inner_text.return_value = "Film"
        cekani = []
        with mock.patch.object(prohlizec, "web_zastaven", return_value=None):
            prohlizec.akce("klavesa", {"klavesa": "Enter"}, page, {"host": "www.familysearch.org", "posledni": 995}, "www.familysearch.org", 1000,
                           spi=cekani.append)
        page.keyboard.press.assert_called_once_with("Enter")
        self.assertGreaterEqual(max(cekani), 5)   # tempo platí i pro klávesu

    def test_jina_klavesa_se_odmitne(self):
        for a in (["klavesa", "Control+S"], ["klavesa"]):
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(prohlizec.main(a), 2)
            self.assertIn("Enter", err.getvalue())


PRIBEH = """---
title: Ukázka
lead: Úvod
rody: 8, 12
---

Společný odstavec.

Jen první rod, viz [jeho příběh](/pribehy/prvni/). <!-- rody: 8 -->

- obecná odrážka
- odrážka prvního rodu <!-- rody: 8 -->
- odrážka druhého rodu <!-- rody: 12 -->

## Kapitola prvního rodu <!-- rody: 8 -->

Skrytý text kapitoly.

## Kapitola pro všechny

Závěr.
"""


class Pribeh(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = tempfile.TemporaryDirectory()
        cls.addClassCleanup(t.cleanup)
        cls.p = Path(t.name) / "p"
        assert novy_projekt(cls.p, "--ukazka").returncode == 0
        d = cls.p / "data"
        (d / "pribehy").mkdir(exist_ok=True)
        for f in (d / "pribehy").glob("*.md"):
            f.unlink()
        (d / "pribehy" / "spolecny.md").write_text(PRIBEH, encoding="utf-8")
        (d / "pribehy" / "prvni.md").write_text("---\ntitle: První\nlead: x\nrod: 8\n---\n\nText.\n", encoding="utf-8")
        w = json.loads((d / "web.json").read_text(encoding="utf-8-sig"))
        w.pop("pribehy", None)
        w["pristupy"] = [{"nazev": "Matka", "koren": [3], "odpoved": "odp1"}]
        (d / "web.json").write_text(json.dumps(w, ensure_ascii=False), encoding="utf-8")

    def export(self, *a):
        r = spust(self.p, "export_web.py", *a)
        return (self.p / "web" / "src" / "generated" / "pribehy" / "spolecny.md").read_text(encoding="utf-8"), r.stdout + r.stderr

    def test_cely_web_i_pristup(self):
        t, _ = self.export()
        for x in ("Jen první rod", "odrážka prvního", "odrážka druhého", "Skrytý text", "Závěr", "## Kapitola prvního rodu"):
            self.assertIn(x, t)
        self.assertNotIn("<!--", t)
        t, vystup = self.export("--pristup", "matka")
        for x in ("Společný odstavec", "obecná odrážka", "odrážka druhého", "## Kapitola pro všechny", "Závěr"):
            self.assertIn(x, t)
        for x in ("Jen první rod", "odrážka prvního", "Kapitola prvního", "Skrytý text", "<!--"):
            self.assertNotIn(x, t)
        self.assertNotIn("/pribehy/prvni/", vystup)

    def test_velky_stav_md(self):
        stav = self.p / "data" / "STAV.md"
        puvodni = stav.read_text(encoding="utf-8")
        self.addCleanup(stav.write_text, puvodni, encoding="utf-8")
        self.assertNotIn("data/STAV.md má", spust(self.p, "kontrola.py", check=False).stdout)
        stav.write_text(puvodni + "- předání\n" * 1500, encoding="utf-8")
        self.assertIn("data/STAV.md má", spust(self.p, "kontrola.py", check=False).stdout)


if __name__ == "__main__":
    unittest.main()
