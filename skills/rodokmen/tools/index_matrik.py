#!/usr/bin/env python3
"""Společný index matrik (github.com/pe-pan/matriky-index): zápisy, které už přečetli jiní čtenáři, podle obce.

Použití (z kořene projektu):
  index_matrik.py Holice                                  knihy s přečtenými zápisy z obce
  index_matrik.py Holice --jmeno Novák [--typ N|O|Z] [--od 1790] [--do 1810] [--max 40]
                                                          zápisy, ve kterých jméno stojí (i starý pravopis: Nowak)
  index_matrik.py slatina-brno-mesto …                    stejnojmenné obce: klíč z nabídky, kterou nástroj vypíše;
                                                          s --jmeno, --typ nebo roky se prohledají všechny najednou

Je to VODÍTKO, ne doklad: cizí čtení, často strojové, říká jen, kterou knihu a snímek otevřít. Zápis přečti sám ze snímku a do dat ho
dej až pak (SKILL.md, Fáze 2). Nic nenalezeno neznamená, že zápis v knize není – index má jen část knih. Stahuje se jen
soubor obce, jména předků se nikam neposílají; soubory se drží den v pracovni/index_matrik/. Strojový text celých knih prohledá web
https://pe-pan.github.io/matriky-index/. Data CC BY 4.0: převezmeš-li odtud něco, uveď „matriky-index“ a kdo zápis četl.
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import soubory  # noqa: E402 – zápis, který počká na zamčený soubor
from jmena import bez_diakritiky, prijmeni_klic  # noqa: E402

for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "pracovni", "index_matrik")
BASE = "https://pe-pan.github.io/matriky-index/data/"
DEN = 24 * 3600
NAJEDNOU = 12   # nejvíc souborů stejnojmenných obcí na jeden dotaz


def klic(obec):
    """„Panská Ves“ → „panska-ves“ (název souboru obce)."""
    return re.sub(r"[^a-z0-9]+", "-", bez_diakritiky(obec)).strip("-")


def stahni(cesta):
    """JSON z indexu nebo z dnešní kopie; None = soubor v indexu není."""
    kopie = os.path.join(CACHE, os.path.basename(cesta))
    if os.path.exists(kopie) and time.time() - os.path.getmtime(kopie) < DEN:
        try:
            with open(kopie, encoding="utf-8") as f:
                return json.load(f)
        except ValueError:
            pass   # poškozená kopie: stáhnout znovu
    try:
        req = urllib.request.Request(BASE + urllib.parse.quote(cesta), headers={"User-Agent": "rodokmen"})
        with urllib.request.urlopen(req, timeout=60) as r:
            text = r.read().decode("utf-8")
        data = json.loads(text)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        sys.exit(f"Index matrik neodpověděl ({e}). Zkus to později, nebo hledej na {BASE[:-5]}")
    except (OSError, ValueError) as e:
        sys.exit(f"Index matrik se nepodařilo načíst ({e}). Zkus to později, nebo hledej na {BASE[:-5]}")
    os.makedirs(CACHE, exist_ok=True)
    soubory.zapis_text(kopie, text)
    return data


def najdi_obec(obce, dotaz):
    """[klíč souboru] obcí, které dotazu odpovídají: přesný klíč, jinak stejné jméno s okresem a staré tvary („Weselcz (Oselce)“)."""
    k = klic(dotaz)
    if not k:
        return []
    stejne = [x for x, o in obce.items() if x == k or o.get("okres") and x == f"{k}-{klic(o['okres'])}"]
    if k in obce and "-" in k and len(stejne) == 1:
        return stejne
    tvar = re.compile(rf"(?:^|-){re.escape(k)}(?:-|$)")
    stare = [x for x, o in obce.items() if x not in stejne
             and any(klic(c) == k for n in o.get("nazvy") or [] for c in re.split(r"[()/=]", str(n)))]
    return stejne + stare or [x for x in obce if tvar.search(x)]


def _rok(z):
    m = re.search(r"\b1[4-9]\d\d\b|\b20\d\d\b", str(z.get("datum") or ""))
    return int(m[0]) if m else None


def vyber(zapisy, jmeno="", typ="", od=None, do=None):
    """Zápisy se jménem (každé slovo dotazu, volně podle příjmení i začátku slova), druhem a rokem; zápis bez roku zůstane."""
    slova = [(bez_diakritiky(s), prijmeni_klic(s)) for s in re.findall(r"\w+", jmeno)]
    out = []
    for z in zapisy:
        r = _rok(z)
        if typ and str(z.get("typ") or "").upper()[:1] != typ or r and (od and r < od or do and r > do):
            continue
        v_zapisu = [(bez_diakritiky(s), prijmeni_klic(s)) for s in re.findall(r"[^\W\d_]+", f"{z.get('osoby') or ''} {z.get('ostatni') or ''}")]
        if all(any(a == x or len(a) > 3 and x.startswith(a) or b and b == y for x, y in v_zapisu) for a, b in slova):
            out.append(z)
    return sorted(out, key=lambda z: str(z.get("datum") or "9"))


def cisty(s, n=400):
    """Cizí text do terminálu: jeden řádek, bez řídicích znaků."""
    s = re.sub(r"[\x00-\x1f\x7f-\x9f\s]+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[:n - 1] + "…"


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("obec")
    p.add_argument("--jmeno", default="")
    p.add_argument("--typ", choices=("N", "O", "Z"), default="")
    p.add_argument("--od", type=int)
    p.add_argument("--do", type=int)
    p.add_argument("--max", type=int, default=40)
    a = p.parse_args(argv)
    obce = stahni("obce.json") or {}
    nalezene = najdi_obec(obce, a.obec)
    if not nalezene:
        print(f"Obec „{a.obec}“ v indexu není. Zkus starý nebo německý název; index má jen část knih, zápis může existovat.")
        return 1
    filtr = a.jmeno or a.typ or a.od or a.do
    if len(nalezene) > (NAJEDNOU if filtr else 1):
        print(f"„{a.obec}“ má v indexu víc souborů, vyber podle okresu nebo farnosti:")
        for k in nalezene[:30]:
            o = obce[k]
            fary = ", ".join(dict.fromkeys(cisty(v.get("farnost"), 40) for v in (o.get("vyskyty") or [])[:4]))
            print(f"  {k} – {o.get('zapisu', 0)} zápisů" + (f", okres {cisty(o['okres'], 40)}" if o.get("okres") else "") + (f", farnost {fary}" if fary else ""))
        if len(nalezene) > 30:
            print(f"  … a dalších {len(nalezene) - 30}")
        return 0
    zapisy, knihy = [], {}
    for k in nalezene:
        data = stahni(f"obce/{k}.json")
        if data is None:
            print(f"Soubor obce {k} v indexu chybí, zkus to za chvíli (index se možná právě sestavuje).")
            continue
        zapisy += data.get("precteno") or []
        knihy.update(data.get("knihy") or {})
    vybrane = vyber(zapisy, a.jmeno, a.typ, a.od, a.do)
    print(f"{', '.join(nalezene)}: {len(zapisy)} zápisů v {len(knihy)} knihách" + (f", vyhovuje {len(vybrane)}" if filtr else ""))
    pouzite = {z.get("kniha") for z in vybrane}
    for i, k in knihy.items():
        if i in pouzite:
            n = sum(z.get("kniha") == i for z in vybrane)
            print(f"  [{cisty(i, 60)}] {cisty(k.get('nazev'), 160)} | farnost {cisty(k.get('farnost'), 60)} | {cisty(k.get('roky'), 30)} | {n} záp. | {cisty(k.get('url'), 200)}")
    if filtr:
        for z in vybrane[:a.max]:
            print(f"\n{cisty(z.get('datum'), 20)} {cisty(z.get('typ'), 10)} {cisty(z.get('obec'), 60)} | {cisty(z.get('kniha'), 60)}, snímek {cisty(z.get('snimek'), 20)}"
                  f"\n  {cisty(z.get('osoby'))}" + (f"\n  {cisty(z.get('ostatni'), 250)}" if z.get("ostatni") else "")
                  + f"\n  jistota: {cisty(z.get('jistota'), 80) or '?'}; četl: {cisty(z.get('cetl'), 80) or '?'}")
        if len(vybrane) > a.max:
            print(f"\n… a dalších {len(vybrane) - a.max} (--max, --typ, --od, --do)")
    print("\nVodítko, ne doklad: zápis přečti sám ze snímku. Zdroj: matriky-index, CC BY 4.0."
          + ("" if vybrane else " Nenalezeno neznamená, že zápis v knize není."))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
