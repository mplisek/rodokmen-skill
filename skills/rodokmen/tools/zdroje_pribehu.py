#!/usr/bin/env python3
"""Zdroje pod příběhem na webu (volá export_web.py; samostatně se nespouští).

Převzato z forku mosladil/rodokmen-skill (MIT).

Zdroj příběhu je každý zápis, na který text odkazuje (/zdroj/<klíč>/), a řádky na konci kteréhokoli oddílu:
  Zápisy: klic_zapisu_1, klic_zapisu_2
  Zdroj: Kronika obce Lhota, s. 12          (literatura, web, vyprávění rodiny; jde i „Prameny: …“ a odkaz [text](adresa))
Zápisy osob, které příběh jen zmiňuje, se nedomýšlejí: nemusí být tím, z čeho věta vznikla.
"""
import re

RADEK = re.compile(r"(?m)^(Zápisy?|Zdroje?|Prameny?):[ \t]*(\S.*)\n?")


def rozeber(md):
    """(text bez řádků se zdroji, [{"zapis": klíč} | {"text": …}] v pořadí výskytu, každý jednou)."""
    nalezy = [(m.start(), {"zapis": m[1]}) for m in re.finditer(r"/zdroj/([^/)#\s\"'<>]+)", md)]
    for m in RADEK.finditer(md):
        if m[1].startswith("Zápis"):
            nalezy += [(m.start(), {"zapis": k}) for k in re.split(r"[,;\s]+", m[2].strip().rstrip(".")) if k]
        else:
            nalezy.append((m.start(), {"text": m[2].strip()}))
    out = []
    for _, z in sorted(nalezy, key=lambda x: x[0]):
        if z not in out:
            out.append(z)
    return RADEK.sub("", md), out
