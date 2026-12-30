"""mapka.py a zdroje_pribehu.py: místa života osoby z údajů a zdroje pod příběhem. Údaje jsou vymyšlené."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import export_web as ew  # noqa: E402
import mapka  # noqa: E402
import zdroje_pribehu  # noqa: E402

MISTA = {"Humpolec": "Humpol", "Holice": "Holic", "Ostřetín": "Ostřetín", "Chlum": r"Chlum(?:u|ě)?\b", "Hradec": "Hrad(?:ec|ci)", "Nový Hradec": "Nov(?:ý|ém) Hrad(?:ec|ci)"}
GEO = [(dict(name=n, slug=ew.slugify(n), lat=50 + i / 10, lon=15.0), re.compile(rx)) for i, (n, rx) in enumerate(MISTA.items())]

PRIPADY = [   # údaje vedle narození v Humpolci → místa kromě něj
    (["sedlák v Ostřetíně č. 7", "× 1880 Chlum, Marie Nová", "† 1910 Holice"], ["death:Holice", "home:Ostřetín", "marriage:Chlum"]),
    (["povolání: kovář v Holicích (1784)"], ["home:Holice"]),
    (["† 3. 4. 1850 Ostřetín; pohřben 5. 4. u sv. Víta v Holicích"], ["death:Ostřetín", "grave:Holice"]),
    (["pohřben 15. 10. 1705 z Holic, 70 let"], []),
    (["1782 při druhém sňatku chalupník; svědek Jan Novák z Holic"], []),
    (["dcera Anna se 1777 provdala v Ostřetíně za Jana Nováka z Holic"], []),
    (["19. 11. 1783 zemřel syn Václav, 6 let; Holice č. 75"], []),
    (["× 1880 Marie Nová z Ostřetína"], []),
    (["z Holic č. 13"], ["home:Holice"]),
    (["sedlák v Ostřetíně, syn Karla, sedláka v Holicích", "otec Karel z Holic", "rodiče bydleli v Holicích"], ["home:Ostřetín"]),
    (["podučitel v Ostřetíně (Seznam 1855: Jan; asi Holice)"], ["home:Ostřetín"]),
    (["vyloučeno: Jan Novák z Holic není jeho otec"], []),
    (["chalupník v Ostřetíně, panství Holice", "bydlel v osadě (fara Holice)", "poddaný pánů z Holic"], ["home:Ostřetín"]),
    (["sedlák v Novém Hradci"], ["home:Nový Hradec"]),
    (["sedlák v Chlumu u Holic"], ["home:Chlum"]),
    (["2× 1880 Holice, Marie Nová", "nejspíš † 1890 Ostřetín"], ["death:Ostřetín", "marriage:Holice"]),
    (["z Ostřetína čp. 1, × 1800 Holice, Anna"], ["home:Ostřetín", "marriage:Holice"]),
    (["zemřel 1850 v Holicích"], ["death:Holice"]),
    (["zemřela mu manželka 1850 v Holicích"], []),
    (["křest vnuka 1800 v Holicích"], []),
    (["podruh u Jana Chlumského v Ostřetíně"], ["home:Ostřetín"]),
    (["† 1682, pohřben 14. 2. 1682 v Kotěhůlkách, z Holic"], []),
    (["urna uložena 5. 5. 1931 v rodinném hrobě, Holice"], ["grave:Holice"]),
    (["1745 svatba jako mládenec s Annou Novou; poddaná do Holic"], []),
    (["1859 jeho žáky zkoušel v Holicích děkan"], []),
    (["syn Jan, × 1800 Holice"], []),
    (["× 1. 1800 Holice, Marie; × 2. 1810 Chlum, Anna"], ["marriage:Chlum", "marriage:Holice"]),
    (["podruhé × 1700 Holice, Marie"], ["marriage:Holice"]),
    (["× Marie Nová, děvečka v Holicích"], []),
    (["sedlák v Holicích", "1800 rychtář v Holicích"], ["home:Holice"]),
]


def body(*fakty, muz=True):
    return sorted(f"{p['t']}:{p['name']}" for p in mapka.mapka_osoby(fakty, muz, GEO, ew.vlastni_text, ew.MISTO_CIZI))


class Mapka(unittest.TestCase):
    def test_mista(self):
        for fakty, ceka in PRIPADY:
            with self.subTest(fakty=fakty):
                self.assertEqual(body("* 1850 Humpolec (fara Holice), syn Karla z Ostřetína", *fakty), sorted([*ceka, "birth:Humpolec"]) if ceka else [])

    def test_zena_a_jedine_misto(self):
        self.assertEqual(body("* 1850 Humpolec", "× Jan Nový, kovář v Holicích", muz=False), ["birth:Humpolec", "home:Holice"])
        self.assertEqual(body("* 1850 Humpolec", "sedlák v Humpolci"), [])


class Zdroje(unittest.TestCase):
    def test_rozeber(self):
        md = "Text [zápis](/zdroj/a_1/) a znovu [týž](/zdroj/a_1/).\n\nZápisy: b_2, a_1; c_3.\nZdroj: Kronika obce, s. 12\n\n## Dál\nZdroj byl vydatný.\n"
        text, zdroje = zdroje_pribehu.rozeber(md)
        self.assertEqual(zdroje, [{"zapis": "a_1"}, {"zapis": "b_2"}, {"zapis": "c_3"}, {"text": "Kronika obce, s. 12"}])
        self.assertNotIn("Zápisy:", text)
        self.assertIn("Zdroj byl vydatný.", text)

    def test_odkaz_v_html_prameny_a_text_bez_zdroju(self):
        self.assertEqual(zdroje_pribehu.rozeber('<a href="/zdroj/mapa/">mapa</a> [znovu](/zdroj/mapa/#prepis)\nPrameny: [kniha](https://example.invalid/a)\n')[1],
                         [{"zapis": "mapa"}, {"text": "[kniha](https://example.invalid/a)"}])
        beze = "Text s [osobou](/osoba/jan-novak-1700/). Zdrojem obživy byl mlýn.\n"
        self.assertEqual(zdroje_pribehu.rozeber(beze), (beze, []))


if __name__ == "__main__":
    unittest.main()
