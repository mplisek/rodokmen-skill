"""tools/domy_export.py: seznam adres chybějících na mapě píše jen export celého rodokmenu."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import domy_export  # noqa: E402


class Chybi(unittest.TestCase):
    def export(self, pristup):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            bod = dict(type="Feature", geometry=dict(type="Point", coordinates=[15, 50]), properties=dict(id="lhota-1", obec="Lhota", cp=1))
            (t / "domy.geojson").write_text(json.dumps(dict(type="FeatureCollection", features=[bod])), encoding="utf-8")
            (t / "chybi.txt").write_text("původní", encoding="utf-8")
            jan = dict(name="Jan Malý", slug="jan", k=2, years="", facts=["* 1850 Lhota čp. 7"], note="", line=None, gen=1)
            (t / "site.json").write_text(json.dumps(dict(people=dict(jan=jan), records=[], lines={}, **pristup)), encoding="utf-8")
            with mock.patch.multiple(domy_export, ROOT=str(t), SRC=str(t), SITE=str(t / "site.json"), OUT=str(t / "domy.json"), PUB=str(t / "pub")), \
                    contextlib.redirect_stdout(io.StringIO()):
                domy_export.main()
            return (t / "chybi.txt").read_text(encoding="utf-8")

    def test_jen_cely_rodokmen(self):
        self.assertIn("Lhota čp. 7", self.export({}))
        self.assertIn("Lhota čp. 7", self.export(dict(pristup=dict(id="vse"))))
        self.assertEqual(self.export(dict(pristup=dict(id="babicka"))), "původní")


if __name__ == "__main__":
    unittest.main()
