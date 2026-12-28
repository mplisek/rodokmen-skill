"""scripts/testy.py --od: na GitHubu smí zkrátit sadu jen tehdy, když se od otestovaného commitu změnily jen návody."""
import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("testy", REPO / "scripts" / "testy.py")
testy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(testy)


class Od(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(t.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(t.name)
        self.git("init", "-q")
        self.zaklad = self.commit("skills/rodokmen/tools/x.py", "README.md")

    def git(self, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *a],
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, *soubory):
        for s in soubory:
            Path(s).parent.mkdir(parents=True, exist_ok=True)
            with open(s, "a", encoding="utf-8") as f:
                f.write("x\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "x")
        return self.git("rev-parse", "HEAD")

    def test_jen_navody(self):
        self.commit("README.md", "skills/rodokmen/SKILL.md", "skills/rodokmen/reference/web.md", "tests/brzda/README.md")
        self.assertTrue(testy.jen_navody(self.zaklad))
        self.commit("skills/rodokmen/tools/x.py")   # nástroj změněný dřív se nesmí ztratit za dalším pushem návodů
        self.commit("README.md")
        self.assertFalse(testy.jen_navody(self.zaklad))

    def test_vse_kdyz_to_neni_jiste(self):
        for s in ("skills/rodokmen/template/data/STAV.md", "skills/rodokmen/VERZE", ".github/workflows/testy.yml"):
            od = self.git("rev-parse", "HEAD")
            self.commit(s)
            self.assertFalse(testy.jen_navody(od), s)
        for od in ("", "0" * 40, "--output=x", "main"):
            self.assertFalse(testy.jen_navody(od), od)

    def test_prejmenovany_nastroj_neni_navod(self):
        self.git("mv", "skills/rodokmen/tools/x.py", "x.md")
        self.git("commit", "-qm", "x")
        self.assertFalse(testy.jen_navody(self.zaklad))

    def test_seznam_existuje(self):
        os.chdir(REPO)
        self.assertLessEqual(set(testy.NAVODY), set(testy.casti()))


if __name__ == "__main__":
    unittest.main()
