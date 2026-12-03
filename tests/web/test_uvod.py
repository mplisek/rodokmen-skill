#!/usr/bin/env python3
"""Úvod webu: značky {pocet_rodu}, {rody}, {koren} a upozornění na ručně napsaný počet rodů. Bez sítě."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "rodokmen", "tools"))
import export_web  # noqa: E402
import kontrola  # noqa: E402

LINES = {9: ("Dvořákovi", "x"), 8: ("Novákovi", "x")}


class Uvod(unittest.TestCase):
    def test_znacky(self):
        uvod = {"nadpis": "{koren}", "odstavce": ["Rodů: {pocet_rodu} ({rody})."], "foto": "k"}
        ven = export_web.dopln_uvod(uvod, {"LINES": LINES, "P": {1: {"n": "Jan Vzorný"}}})
        self.assertEqual(ven, {"nadpis": "Jan Vzorný", "odstavce": ["Rodů: 2 (Novákovi, Dvořákovi)."], "foto": "k"})
        self.assertEqual(uvod["nadpis"], "{koren}")   # původní nastavení se nemění

    def test_pocet_rodu(self):
        def varovani(text, **cfg):
            return kontrola.pocet_rodu_v_uvodu(dict(cfg, uvod={"odstavce": [text]}), LINES)
        self.assertEqual(len(varovani("Šest rodů z Čech.")), 1)
        self.assertEqual(varovani("Dva rody z Čech."), [])
        self.assertEqual(len(varovani("Dva rody z Čech.", pristupy=[{}])), 1)
        self.assertEqual(varovani("Rodů: {pocet_rodu}, 5 rodáků.", pristupy=[{}]), [])


if __name__ == "__main__":
    unittest.main()
