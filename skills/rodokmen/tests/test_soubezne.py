"""soubezne.py: pořadí výsledků, omezená paměť a chyby; otisk brány se souběžným čtením nemění."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import brana  # noqa: E402
import export_web  # noqa: E402
import ged_export  # noqa: E402
import soubezne  # noqa: E402


class Soubezne(unittest.TestCase):
    def test_poradi_a_davky(self):
        nabrano = []

        def zdroj():
            for i in range(200):
                nabrano.append(i)
                yield i
        it = soubezne.po_davkach(lambda x: x * 2, zdroj())
        self.assertEqual(next(it), (0, 0))
        self.assertEqual(len(nabrano), soubezne.DAVKA)   # další dávka se načte, až když je potřeba
        self.assertEqual(list(it), [(i, 2 * i) for i in range(1, 200)])

    def test_chyba_projde_ven(self):
        with self.assertRaises(ZeroDivisionError):
            list(soubezne.po_davkach(lambda x: 1 // x, [1, 0]))

    def test_otisk_brany(self):
        with tempfile.TemporaryDirectory() as d:
            for i in range(150):
                p = Path(d) / f"s{i % 3}" / f"{i:03}.html"
                p.parent.mkdir(exist_ok=True)
                p.write_text(f"stránka {i}", encoding="utf-8")
            (Path(d) / "a.jpg").write_bytes(b"123")
            h = hashlib.sha256(b"a.jpg" + b"3")   # obrázek jen velikostí, stránky obsahem, v pořadí složek
            for s in range(3):
                for i in range(s, 150, 3):
                    h.update(f"s{s}/{i:03}.html".encode() + f"stránka {i}".encode("utf-8"))
            self.assertEqual(brana._otisk(d, jen_obsah_textu=True), h.hexdigest()[:16])


class UmrtiPoCarce(unittest.TestCase):
    """Pole y „* 1754 (?), † 1835“ (úmrtí bez pomlčky) čtou stejně i data pro výpis předků a GEDCOM."""
    def test_vypis_predku(self):
        dat = lambda y, *f: export_web.full_dates({"y": y, "f": list(f)})   # noqa: E731
        self.assertEqual(dat("* 1754 (?), † 1835"), "* 1754 (?) – † 1835")
        self.assertEqual(dat("* asi 1650–1655, † 1700"), "* asi 1650–1655 – † 1700")
        self.assertEqual(dat("* 1754, † 1835", "* 3. 2. 1754 Lhota"), "* 3. 2. 1754 – † 1835")
        self.assertEqual(dat("* 1754 – † 1835"), "* 1754 – † 1835")

    def test_gedcom(self):
        roky = lambda y: ged_export.life_years({"y": y}, [])   # noqa: E731
        self.assertEqual(roky("* 1754 (?), † 1835"), (1754, 1835, True))
        self.assertEqual(roky("* 1920–1925, † 1990"), (1920, 1990, True))   # dřív úmrtí 1925 = konec ochrany údajů
        self.assertEqual(roky("* 1950–1955"), (1955, None, False))


if __name__ == "__main__":
    unittest.main()
