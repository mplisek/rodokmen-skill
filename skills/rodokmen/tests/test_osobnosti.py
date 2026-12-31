"""osobnosti.py: na stránku Osobnosti jen vlastní povolání předka, ne slovo z věty o někom jiném. Vymyšlené údaje, bez sítě."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from osobnosti import obor  # noqa: E402


class Obor(unittest.TestCase):
    def test_vlastni_povolani(self):
        for fakt, ceka in (("rychtář ve Lhotě (1744)", "rychtář ve Lhotě (1744)"), ("městský radní ve Lhotě", "městský radní ve Lhotě"),
                           ("sedlák a rychtář, čp. 4", "rychtář"), ("bývalý rychtář", "bývalý rychtář"),
                           ("školní učitel, z Vsi čp. 3", "školní učitel"), ("1820 kantor (kniha 5, snímek 12)", "1820 kantor"),
                           ("rychtář (1835, 1836)", "rychtář (1835, 1836)")):
            self.assertEqual((obor([fakt]) or ("", None))[1], ceka, fakt)

    def test_nekdo_jiny_nebo_prijmeni(self):
        for fakt in ("* 1. 1. 1800 Lhota, křtil kaplan Jan", "syn rychtáře Jana", "dcera Jana, učitele", "× 1820 Lhota, svědek rychtář", "† 1900 Lhota, lékař Malý",
                     "zemřel v okresní nemocnici", "vdova po učiteli", "Kaplan Jan", "poprvé ženatý 1820, oddával farář"):
            self.assertIsNone(obor([fakt]), fakt)

    def test_mistri_a_sedlaci_na_web_nejdou(self):
        self.assertIsNone(obor(["mlynář ve Lhotě", "sedlák", "mistr tkadlec"]))
        self.assertEqual(obor(["továrník ve Lhotě"])[0], "Podnikatelé a stavitelé")


if __name__ == "__main__":
    unittest.main()
