"""novy_projekt.py: založení, aktualizace staršího projektu (zálohy webu, nástroje, data), nastavení .claude/settings.json."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import SKILL, TOOLS, novy_projekt_primo as novy_projekt  # noqa: E402

sys.path.insert(0, str(TOOLS))


class NovyProjekt(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.p = self.tmp / "rodokmen"
        r = novy_projekt(self.p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def tearDown(self):
        self._tmp.cleanup()

    def nastaveni(self):
        return json.loads((self.p / ".claude" / "settings.json").read_text(encoding="utf-8"))

    def test_zalozeni(self):
        for f in ("CLAUDE.md", ".gitignore", ".gitattributes", "data/osoby.py", "web/package.json", "tools/slusne.py",
                  "tools/soubory.py", "tools/cache.py", ".claude/launch.json"):
            self.assertTrue((self.p / f).exists(), f)
        self.assertEqual((self.p / ".skill_verze").read_text(encoding="utf-8").strip(),
                         (SKILL / "VERZE").read_text(encoding="utf-8").strip())
        self.assertNotIn("permissions", self.nastaveni())   # plošný zákaz curl/wget od 0.10.1-fork.2 není, jen hlídač
        self.assertIn("hlidac_site.py", json.dumps(self.nastaveni()["hooks"]))

    def test_help_nezalozi_slozku(self):
        r = novy_projekt("--help")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((Path.cwd() / "--help").exists())

    def test_aktualizace_necha_vlastni_upravy_a_data(self):
        # od 0.8.0 projekt pamatuje šablonu (.skill_sablona/): vlastní úprava při nezměněné šabloně zůstane
        index = self.p / "web" / "src" / "pages" / "index.astro"
        sablona = index.read_text(encoding="utf-8")
        index.write_text(sablona + "\n<!-- moje úprava -->\n", encoding="utf-8")
        osoby = self.p / "data" / "osoby.py"
        osoby.write_text(osoby.read_text(encoding="utf-8") + "\n# moje data\n", encoding="utf-8")
        (self.p / "tools" / "muj_skript.py").write_text("print(1)\n", encoding="utf-8")

        r = novy_projekt(self.p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("moje úprava", index.read_text(encoding="utf-8"))                 # úprava webu zůstala
        self.assertIn("Ponecháno", r.stdout)
        self.assertEqual((self.p / "tools" / "kontrola.py").read_bytes(), (SKILL / "tools" / "kontrola.py").read_bytes())
        self.assertIn("# moje data", osoby.read_text(encoding="utf-8"))                 # data zůstala
        self.assertTrue((self.p / "tools" / "muj_skript.py").exists())                  # cizí soubory nemaže

    def test_presunuty_soubor_nese_vlastni_upravu(self):
        stary, novy = ("src/pages/dum/[id].astro", "src/pages/domy/[id].astro")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "p"
            self.assertEqual(novy_projekt(p).returncode, 0)
            for koren in (p / "web", p / ".skill_sablona" / "web"):   # projekt z verze, kde byla stránka domu na staré cestě
                (koren / stary).parent.mkdir(parents=True)
                (koren / novy).rename(koren / stary)
            text = (p / "web" / stary).read_text(encoding="utf-8") + "<!-- moje mapy -->\n"
            (p / "web" / stary).write_text(text, encoding="utf-8", newline="\n")
            r = novy_projekt(p)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("Přesunuto: web/" + stary, r.stdout)
            self.assertEqual((p / "web" / novy).read_text(encoding="utf-8"), text)
            self.assertFalse((p / "web" / stary).parent.exists())

    def test_presun_dokonci_i_kdyz_slozku_drzi_jiny_program(self):
        """OneDrive nedovolil smazat prázdnou složku: přesun nesmí spadnout a další běh dokončí i uloženou šablonu."""
        import novy_projekt as np
        stary, novy = next(iter(np.PRESUNUTO.items()))
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            for koren in (Path(d), Path(d) / np.SABLONA):
                (koren / stary).parent.mkdir(parents=True)
                (koren / stary).write_text("moje", encoding="utf-8")
            with mock.patch.object(np.os, "rmdir", side_effect=PermissionError):
                np.presun(d, {})
            for koren in (Path(d), Path(d) / np.SABLONA):
                self.assertTrue((koren / novy).is_file())
            (Path(d) / np.SABLONA / novy).rename(Path(d) / np.SABLONA / stary)   # přerušeno po přesunu v projektu
            np.presun(d, {})
            self.assertTrue((Path(d) / np.SABLONA / novy).is_file())

    def test_sablona_dat_bez_front_s_denikem_a_planem(self):
        """Přechod na originál: deník denik.jsonl, plán ukoly.md, archivní dotazy originálu; fronty ani research_log.md ne."""
        d = self.p / "data"
        for f in ("denik.jsonl", "ukoly.md", "archivni_dotazy.md", "STAV.md"):
            self.assertTrue((d / f).exists(), f)
        self.assertFalse((d / "research_log.md").exists())
        self.assertFalse(list(d.glob("ukoly_*.md")))
        stav = (d / "STAV.md").read_text(encoding="utf-8")
        for oddil in ("## Rozpracováno", "## Čeká na rozhodnutí", "### Pravidla od uživatele"):
            self.assertIn(oddil, stav)

    def test_stary_denik_se_nezastini_prazdnym_denik_jsonl(self):
        """Projekt jen s research_log.md: aktualizace nezaloží prázdný denik.jsonl (web by deník ztratil), poradí migraci."""
        d = self.p / "data"
        (d / "denik.jsonl").unlink()
        (d / "research_log.md").write_text("# Výzkumný deník\n\n| # | datum |\n|---|---|\n| 1 | 2026-01-01 |\n", encoding="utf-8")
        r = novy_projekt(self.p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse((d / "denik.jsonl").exists())
        self.assertIn("denik.py migruj", r.stdout)
        self.assertTrue((d / "research_log.md").exists())

    def test_po_prechodu_upozorni_na_research_log_a_smaze_plugin_root(self):
        """Vlastní CLAUDE.md a STAV.md se nepřepisují: odkaz na zrušený research_log.md ohlásí; zbytek hooku agentů smaže."""
        (self.p / "CLAUDE.md").write_text("# Projekt\n\n1. Přečti konec `data/research_log.md`.\n", encoding="utf-8")
        (self.p / "pracovni").mkdir(exist_ok=True)
        (self.p / "pracovni" / ".plugin_root").write_text("C:/jinde/rodokmen-skill", encoding="utf-8")
        r = novy_projekt(self.p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("POZOR: CLAUDE.md odkazuje na research_log.md (řádky 3)", r.stdout)
        self.assertFalse((self.p / "pracovni" / ".plugin_root").exists())

    def test_poznamky_pro_skill_v_data_a_presun_z_korene(self):
        nove = self.p / "data" / "poznamky_pro_skill.md"
        self.assertTrue(nove.exists())
        self.assertFalse((self.p / "poznamky_pro_skill.md").exists())
        # starší projekt: poznámky v kořeni → aktualizace je přesune do data/ i s obsahem
        nove.unlink()
        (self.p / "poznamky_pro_skill.md").write_text("# moje poznámky\n", encoding="utf-8")
        r = novy_projekt(self.p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Přesunuto: poznamky_pro_skill.md", r.stdout)
        self.assertEqual(nove.read_text(encoding="utf-8"), "# moje poznámky\n")
        self.assertFalse((self.p / "poznamky_pro_skill.md").exists())
        # obojí: nic se nepřepíše, jen upozornění
        (self.p / "poznamky_pro_skill.md").write_text("# jiné\n", encoding="utf-8")
        r = novy_projekt(self.p)
        self.assertIn("POZOR: poznamky_pro_skill.md je v kořeni projektu i v data/", r.stdout)
        self.assertEqual(nove.read_text(encoding="utf-8"), "# moje poznámky\n")

    def test_nastaveni_zachova_cizi_klice_a_prepina_hlidac(self):
        s = self.nastaveni()
        s["enabledPlugins"] = {"rodokmen@rodokmen-skill": True}
        s.setdefault("permissions", {}).setdefault("deny", []).append("Bash(rm:*)")
        (self.p / ".claude" / "settings.json").write_text(json.dumps(s), encoding="utf-8")

        self.assertEqual(novy_projekt(self.p, "--hlidac").returncode, 0)
        s = self.nastaveni()
        self.assertEqual(s["enabledPlugins"], {"rodokmen@rodokmen-skill": True})
        self.assertEqual(s["permissions"]["deny"], ["Bash(rm:*)"])   # vlastní pravidlo zůstalo, plošný zákaz se nepřidává
        self.assertIn("hlidac_site.py", json.dumps(s["hooks"]))

        self.assertEqual(novy_projekt(self.p).returncode, 0)          # bez přepínače hlídač zůstane
        self.assertIn("hlidac_site.py", json.dumps(self.nastaveni()["hooks"]))
        self.assertEqual(novy_projekt(self.p, "--bez-hlidace").returncode, 0)
        s = self.nastaveni()
        self.assertNotIn("hooks", s)
        self.assertEqual(s["enabledPlugins"], {"rodokmen@rodokmen-skill": True})

    def test_skripty_sh_maji_lf(self):
        for sh in (self.p / "tools").glob("*.sh"):
            self.assertNotIn(b"\r\n", sh.read_bytes(), sh.name)


if __name__ == "__main__":
    unittest.main()
