"""tools/doklady.py: co je u osoby doložené zápisem a co zbývá (značky * × † na webu)."""
import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pomocne import TOOLS  # noqa: E402

sys.path.insert(0, str(TOOLS))
import doklady  # noqa: E402

DNES = datetime.date(2026, 12, 28)


def z(key, kind, date, index=False):
    return dict(key=key, kind=kind, date=date, index=index)


def stav(f=(), zapisy=(), y="", **k):
    return doklady.stav({"y": y, "f": list(f)}, list(zapisy), dnes=DNES, **k)


class Doklady(unittest.TestCase):
    def test_stavy(self):
        for fakta, zapisy, ceka in (
                (["* 14. 2. 1850 Holice"], [z("a", "N", "15. 2. 1850")], "ano"),
                (["* 30. 12. 1850 Holice"], [z("a", "N", "1. 1. 1851")], "ano"),       # křest až po Novém roce
                (["* 14. 2. 1850 Holice"], [], "hledat"),
                (["* 14. 2. 1850 Holice"], [z("a", "N", "3. 5. 1880")], "hledat"),     # křest syna není narození otce
                (["* 14. 2. 1850 Holice"], [z("a", "N", "1850", True)], "hledat"),     # jen rejstřík
                (["* asi 1850 Holice"], [z("a", "N", "1850")], "ano"),
                (["* asi 1850 Holice"], [], "nezname"),
                (["* před 1850 Holice"], [z("a", "N", "1840")], "nezname"),
                ([], [], "nezname"),
                (["* 14. 2. 1940 Holice"], [], "pozadat"),                             # kniha je na matričním úřadě
                (["* 14. 2. 1850 Holice (kniha není online)"], [], "pozadat"),
                (["* 14. 2. 1750 Holice (zápis se nedochoval)"], [], "neni")):
            with self.subTest(fakta=fakta, zapisy=zapisy):
                self.assertEqual(stav(fakta, zapisy)["N"], ceka)

    def test_role_rozhoduje(self):
        zapis = [z("a", "N", "15. 2. 1850")]
        self.assertEqual(stav(["* 14. 2. 1850 Holice"], zapis, role={"a": "kmotr"})["N"], "hledat")
        self.assertEqual(stav(["* asi 1840"], zapis, role={"a": "křtěnec"})["N"], "ano")

    def test_duvod_z_poznamky(self):
        for note, y, ceka in (
                ("Otec Jana. Křestní zápis 1850 online není.", "1850–1920", "pozadat"),
                ("Křest 1850 (farnost Lhota) ani sňatek 1875 online nejsou.", "1850–1920", "pozadat"),
                ("Křest 1850 je jen z rejstříku, kniha křtů 1845–1860 se nedochovala.", "1850–1920", "neni"),
                ("Kniha křtů 1845–1860 se nedochovala.", "", "neni"),
                ("Kniha křtů 1700–1720 se nedochovala.", "1850–1920", "hledat"),       # jiná léta
                ("Křty po 1860 online nejsou.", "1850–1920", "hledat"),
                ("Křest syna 1850 online není.", "1850–1920", "hledat"),               # o někom jiném
                ("Úmrtí online není.", "1850–1920", "hledat"),                         # o jiné události
                ("Starší křty se nedochovaly.", "1850–1920", "hledat")):
            with self.subTest(note=note):
                self.assertEqual(doklady.stav(dict(y=y, f=[], note=note), [], dnes=DNES)["N"], ceka)
        self.assertEqual(doklady.stav(dict(y="1850–1920", f=[], note="Křest online není."), [z("a", "N", "1850")], dnes=DNES)["N"], "ano")

    def test_duvod_z_rejstriku(self):
        for pole in ("summary", "vdesc"):
            polozka = dict(z("a", "Z", "3. 4. 1890", True), **{pole: "Kniha V online není."})
            self.assertEqual(stav(["† 3. 4. 1890 Lhota"], [polozka], role={"a": "zemřelý"})["Z"], "pozadat")
            self.assertEqual(stav(["† 3. 4. 1890 Lhota"], [polozka], role={"a": "jiné"})["Z"], "hledat")   # rejstřík o někom jiném
            self.assertEqual(stav(["† 3. 4. 1890 Lhota"], [dict(polozka, index=False)], role={"a": "otec"})["Z"], "hledat")

    def test_snatek(self):
        self.assertNotIn("O", stav(["* 1850 Holice"]))                                  # bez rodiny se nehledá
        self.assertEqual(stav(["* 1850 Holice"], rodina=True)["O"], "nezname")
        self.assertNotIn("O", stav(["* 1850 Holice", "sňatek nebyl"], rodina=True))
        druhy = ["× 1. 9. 1875 Lhota, Jan Malý", "× 12. 9. 1889 Lhota, Karel Bílý"]
        self.assertEqual(stav(druhy, [z("a", "O", "12. 9. 1889")])["O"], "ano")

    def test_svobodny_nevyvraci_dolozeny_snatek(self):
        zapis, scitani = [z("a", "O", "5. 2. 1918")], "1910 svobodný, Lhota čp. 5 (sčítání)"
        self.assertEqual(stav([scitani, "× 5. 2. 1918 Lhota"], zapis)["O"], "ano")
        self.assertEqual(stav([scitani, "× 5. 2. 1890 Lhota"])["O"], "hledat")
        self.assertEqual(stav(["× 5. 2. 1918 Lhota, 21 let, svobodná"], zapis, rodina=True)["O"], "ano")
        self.assertEqual(stav([scitani], zapis, role={"a": "ženich"})["O"], "ano")      # sňatek jen v zápisu
        self.assertNotIn("O", stav([scitani], zapis, role={"a": "svědek"}, rodina=True))
        self.assertNotIn("O", stav(["svobodná matka"], rodina=True))
        self.assertNotIn("O", stav(["zemřela svobodná"], rodina=True))

    def test_zijici_a_uplnost(self):
        self.assertNotIn("Z", stav(["* 1950 Brno"], zijici=True))
        self.assertEqual(stav([], y="1850–1920")["Z"], "hledat")
        self.assertEqual(stav([], y="1850–1960")["Z"], "pozadat")
        for stavy, ceka in ((dict(N="ano", Z="ano"), "uplne"), (dict(N="ano", Z="neni"), "co-slo"), (dict(N="ano", Z="hledat"), "castecne")):
            self.assertEqual(doklady.uplnost("doc", stavy), ceka)
            self.assertIsNone(doklady.uplnost("prob", stavy))


if __name__ == "__main__":
    unittest.main()
