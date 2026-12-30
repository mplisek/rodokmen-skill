"""rejstrik.py navrat: stopy z data/k_navratu.md, kterým nastal čas."""
import contextlib
import datetime
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import rejstrik  # noqa: E402

SABLONA = (TOOLS.parent / "template" / "data" / "k_navratu.md").read_text(encoding="utf-8")
RADKY = """| Lhota N 1700 | 5–9 | křest Jana | výpadek webu | 1. 2. 2026 | Claude | 12 |
| Dolany O | 3 | svatba Anny | limit | 1. 1. 2027 | Claude | 13 |
| Kronika | s. 4 | zmínka | jen v knihovně | až bude cesta | uživatel | ? |
| Lhota Z | ? | úmrtí Petra | nečitelné | až archiv obnoví web | Claude | |
"""


def pust(text):
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "data").mkdir()
        if text is not None:
            (Path(d) / "data" / "k_navratu.md").write_text(text, encoding="utf-8")
        out = io.StringIO()
        with mock.patch.object(rejstrik, "ROOT", d), contextlib.redirect_stdout(out):
            rejstrik.navrat(datetime.date(2026, 6, 1))
        return out.getvalue()


class Navrat(unittest.TestCase):
    def test_roztridi(self):
        out = pust(SABLONA + RADKY)
        self.assertIn("## Nastal čas zkusit znovu: 1\n- Lhota N 1700", out)
        self.assertIn("## Čeká na uživatele: 1\n- Kronika", out)
        self.assertIn("## Chybí údaj (doplň): 1\n- Lhota Z", out)
        self.assertIn("Stop celkem 4, dál čeká 2.", out)

    def test_prazdne_a_chybne(self):
        self.assertEqual(pust(SABLONA), "Stop celkem 0, dál čeká 0.\n")
        self.assertIn("Žádné stopy", pust(None))
        self.assertRaises(SystemExit, pust, "| Kniha |\n|---|\n| Lhota |\n")


if __name__ == "__main__":
    unittest.main()
