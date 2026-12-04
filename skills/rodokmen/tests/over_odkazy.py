#!/usr/bin/env python3
"""Ověří, že každý místní odkaz (href/src začínající „/“) v sestaveném webu vede na existující soubor.

Použití: python3 over_odkazy.py <web/dist>   → kód 1 a seznam, když nějaký odkaz nikam nevede (spouští ho CI).
"""
import collections
import json
import os
import re
import sys

ODKAZ = re.compile(r'(?:href|src)="(/[^"#?]*)')


def spolecne(koren, pristup):
    """Obrázky přístupu uložené jednou v dist/_o/: brána přepíše /img|zdroje/<klíč>.jpg jen pro klíče ze seznamu přístupu
    (pracovni/.web_obrazky/pristupy/<id>.json)."""
    seznam = os.path.join(koren, "..", "..", "pracovni", ".web_obrazky", "pristupy", pristup + ".json")
    try:
        with open(os.path.normpath(seznam), encoding="utf-8-sig") as f:
            klice = json.load(f)
    except FileNotFoundError:
        return set()
    return {f"/{sub}/{k}.jpg" for k in klice for sub in ("img", "zdroje")
            if os.path.isfile(os.path.join(koren, "_o", sub, k + ".jpg"))}


def main(dist):
    koren = os.path.abspath(dist)
    if os.name == "nt":   # dlouhé cesty (adresa zápisu bývá dlouhá) – Windows jinak končí na 260 znacích
        koren = "\\\\?\\" + koren
    spatne, priklad, pocet = collections.Counter(), {}, 0
    # web s více přístupy: každá verze v dist/_p/<přístup>/ má vlastní kořen odkazů „/…“
    p_dir = os.path.join(koren, "_p")
    verze = [os.path.join(p_dir, d) for d in sorted(os.listdir(p_dir))] if os.path.isdir(p_dir) else [koren]
    for web in verze:
        sdilene = spolecne(koren, os.path.basename(web)) if os.path.isdir(p_dir) else set()
        for slozka, podslozky, soubory in os.walk(web):
            podslozky[:] = [d for d in podslozky if d not in ("pagefind", "_p")]
            for f in soubory:
                if not f.endswith(".html") or f == "prihlaseni.html":
                    continue
                with open(os.path.join(slozka, f), encoding="utf-8", errors="replace") as fh:
                    for h in ODKAZ.findall(fh.read()):
                        pocet += 1
                        cil = os.path.join(web, *h.strip("/").split("/"))
                        if not (h in sdilene or os.path.isfile(cil) or os.path.isfile(os.path.join(cil, "index.html"))):
                            spatne[h] += 1
                            priklad.setdefault(h, os.path.relpath(slozka, koren))
    print(f"odkazů {pocet}, nefunkčních cílů {len(spatne)}" + (f" ({len(verze)} verzí webu)" if len(verze) > 1 else ""))
    for h, n in spatne.most_common(20):
        print(f"  {n}x {h}   (např. na stránce {priklad[h]})")
    return 1 if spatne or not pocet else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
