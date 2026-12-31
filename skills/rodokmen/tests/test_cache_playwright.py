"""cache.py z-chromu hledá dlaždice i v profilu doplňku Playwright."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import cache  # noqa: E402


class SlozkyProhlizece(unittest.TestCase):
    def test_profil_playwrightu(self):
        with tempfile.TemporaryDirectory() as t:
            lad = os.path.join(t, "lad")
            cil = os.path.join(lad, "ms-playwright-mcp", "mcp-chrome-abc", "Default", "Cache", "Cache_Data")
            os.makedirs(cil)
            os.makedirs(os.path.join(lad, "ms-playwright", "chromium-1", "Default", "Cache", "Cache_Data"))   # program, ne profil
            with mock.patch.dict(os.environ, {"LOCALAPPDATA": lad, "HOME": t, "USERPROFILE": t}):
                self.assertEqual(cache._slozky_prohlizece(), [cil])


if __name__ == "__main__":
    unittest.main()
