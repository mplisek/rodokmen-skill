"""Souběžné čtení a zápis mnoha malých souborů. První čtení čerstvě zapsané stránky zdrží na Windows kontrola antivirem (desítky ms),
po osmi najednou je to několikrát rychlejší. Používá znackuj_rody.py, kontrola_webu.py a brana.py. Nic nestahuje."""
from concurrent.futures import ThreadPoolExecutor
from itertools import islice

VLAKEN, DAVKA = 8, 64   # dávka: v paměti je nejvýš tolik souborů, ne celý web


def po_davkach(fn, polozky):
    """Postupně vydává (položka, fn(položka)) v původním pořadí; fn běží v osmi vláknech, výjimka z ní projde ven."""
    it = iter(polozky)
    with ThreadPoolExecutor(VLAKEN) as vlakna:
        while davka := list(islice(it, DAVKA)):
            yield from zip(davka, vlakna.map(fn, davka))
