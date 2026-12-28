"""novy_projekt.py: přerušená aktualizace, nečitelné složky, cizí hooky a odkaz místo data/ (podle PR #344 originálu)."""
import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS  # noqa: E402


class Preruseni(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.t = Path(os.path.realpath(self._tmp.name))
        spec = importlib.util.spec_from_file_location("novy_projekt_preruseni", TOOLS / "novy_projekt.py")
        self.np = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.np)
        self.skill, self.p = self.t / "skill", self.t / "projekt"
        for jmeno, text in (("VERZE", "9.9.9"), ("tools/example.py", "1\n2\n3\n4\n5\n"), ("template/data/STAV.md", "# Stav\n"),
                            ("template/web/src/pages/test.astro", "x\n"), ("template/CLAUDE.md", "x\n"), ("template/AGENTS.md", "x\n"),
                            ("template/.gitignore", "x\n"), ("template/.gitattributes", "x\n"),
                            ("template/data/poznamky_pro_skill.md", "x\n"), ("template/.claude/launch.json", "{}")):
            (self.skill / jmeno).parent.mkdir(parents=True, exist_ok=True)
            (self.skill / jmeno).write_bytes(text.encode("utf-8"))
        self.np.SKILL = str(self.skill)

    def spust(self, *volby):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["novy_projekt.py", str(self.p), *volby]), contextlib.redirect_stdout(out):
            self.np.main()
        return out.getvalue()

    def obsah(self):
        return {str(f.relative_to(self.p)): f.read_bytes() for f in self.p.rglob("*") if f.is_file()}

    def test_preruseny_zapis_necha_vlastni_upravu(self):
        for kde in ("fsync", "replace"):
            with self.subTest(kde):
                self.spust()
                muj = self.p / "tools" / "example.py"
                muj.write_bytes(b"moje\n2\n3\n4\n5\n")
                (self.skill / "tools" / "example.py").write_bytes(b"1\n2\n3\n4\nnove " + kde.encode() + b"\n")
                ocekavano = b"moje\n2\n3\n4\nnove " + kde.encode() + b"\n"
                with mock.patch.object(os, kde, side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                    self.spust()
                self.assertEqual(muj.read_bytes(), b"moje\n2\n3\n4\n5\n")
                self.spust()
                self.assertEqual(muj.read_bytes(), ocekavano)
                self.assertEqual(list(self.p.rglob("*.tmp")), [])
                muj.write_bytes((self.skill / "tools" / "example.py").read_bytes())
                (self.skill / "tools" / "example.py").write_bytes(b"1\n2\n3\n4\n5\n")

    def test_preruseny_prevod_stareho_projektu_se_dokonci(self):
        """Projekt bez .skill_sablona/: po přerušení se zbylé soubory převedou se zálohou, ne jako konflikt."""
        stary = self.p / "tools" / "example.py"
        stary.parent.mkdir(parents=True)
        stary.write_bytes(b"stary nastroj\n")
        puvodni = self.np.zapis

        def pad(p, *a, **k):
            if os.path.normpath(p) == str(stary):
                raise KeyboardInterrupt
            return puvodni(p, *a, **k)
        with mock.patch.object(self.np, "zapis", pad), self.assertRaises(KeyboardInterrupt):
            self.spust()
        self.assertEqual(stary.read_bytes(), b"stary nastroj\n")
        self.spust()
        self.assertEqual(stary.read_bytes(), b"1\n2\n3\n4\n5\n")
        self.assertTrue(any(f.read_bytes() == b"stary nastroj\n" for f in (self.p / "pracovni").rglob("example.py")))
        self.assertFalse((self.p / ".skill_sablona" / self.np.PREVOD).exists())

    def test_necitelne_zastavi_pred_zmenou(self):
        self.spust()
        (self.skill / "tools" / "example.py").write_bytes(b"nove\n")
        (self.skill / "template" / "web" / "src" / "pages" / "test.astro").write_bytes(b"nove\n")
        pred, otevri, scandir = self.obsah(), open, os.scandir

        def zakaz(puvodni, cil):
            def f(cesta=".", *a, **k):
                if os.path.normpath(str(cesta)) == os.path.normpath(str(cil)):
                    raise PermissionError(13, "Permission denied", str(cesta))
                return puvodni(cesta, *a, **k)
            return f
        zasahy = [mock.patch.object(self.np, "open", zakaz(otevri, self.p / "tools" / "example.py"), create=True)]
        zasahy += [mock.patch.object(os, "scandir", zakaz(scandir, self.t / kde))
                   for kde in ("skill/template/web/src/pages", "projekt/.skill_sablona/web/src/pages", "projekt/web/src/pages")]
        for z in zasahy:
            with z, self.assertRaises(SystemExit) as e:
                self.spust()
            self.assertIn("nejde přečíst", str(e.exception))
            self.assertEqual(self.obsah(), pred)

    def nastaveni(self, data, volba):
        path = self.p / ".claude" / "settings.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.np.nastaveni(str(self.p), volba)
        return json.loads(path.read_text(encoding="utf-8")), out.getvalue()

    def test_cizi_hook_ve_stejne_skupine_zustane(self):
        for volba in (True, False, None):
            for prikaz in ("echo owner", "echo hlidac_site.py"):
                for skript, _ in self.np.HOOKY:
                    with self.subTest(volba=volba, prikaz=prikaz, skript=skript):
                        cizi = {"type": "command", "command": prikaz}
                        oba = [self.np.hook_hlidace(s) for s, _ in self.np.HOOKY]
                        data, _ = self.nastaveni({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [*oba, cizi]}]}}, volba)
                        skupiny = data["hooks"]["PreToolUse"]
                        self.assertTrue(any(h["matcher"] == "Bash" and h["hooks"] == [cizi] for h in skupiny))
                        self.assertEqual(sum(self.np._je_hlidac(x, skript) for h in skupiny for x in h["hooks"]), volba is not False)
                        self.assertEqual(self.nastaveni(data, None)[0], data)   # další aktualizace už nic nemění

    def test_necekany_tvar_zustane(self):
        for data in ([], {"hooks": []}, {"hooks": {"PreToolUse": ["x"]}}, {"permissions": {"deny": "text"}},
                     {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [17]}]}}):
            with self.subTest(data):
                po, out = self.nastaveni(data, True)
                self.assertEqual(po, data)
                self.assertIn("nečekaný tvar", out)

    def test_data_se_nekopiruji_pres_odkaz_ven(self):
        venku = self.t / "venku"
        self.p.mkdir()
        venku.mkdir()
        if os.name == "nt":
            subprocess.run(["cmd", "/c", "mklink", "/J", str(self.p / "data"), str(venku)], check=True, capture_output=True, timeout=10)
        else:
            os.symlink(venku, self.p / "data")
        self.assertIn("vede mimo projekt", self.spust())
        self.assertEqual(os.listdir(venku), [])


if __name__ == "__main__":
    unittest.main()
