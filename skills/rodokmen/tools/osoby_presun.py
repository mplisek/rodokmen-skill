#!/usr/bin/env python3
"""Smazání osoby a povýšení příbuzného z RODINA na číslo přímého předka. Volá ho jen tools/oprava.py (záloha, kontrola dat,
vrácení a historie jsou tam):

  {"soubor": "osoby", "skupina": "RODINA", "klic": "jan-vzorny-1790", "povys": 16}
  {"soubor": "osoby", "skupina": "RODINA", "klic": "omylem-zalozena", "smaz": true}

Povýšení: položka se přesune z RODINA do P pod nové číslo a odkazy na zkratku se přepíšou na číslo (data/osoby.py,
účastníci zápisů, dokumenty, stavby, koren přístupů ve web.json). Pole sex, otec, matka, partner, v, rel položka v P nemá
(vazby dává číslo) – nástroj vypíše, co vypadlo. Deník se nepřepisuje (jen se přidává).
Smazání: jen osoba, na kterou nic neodkazuje; jinak se odmítne a vypíše, kde odkazy jsou.
"""
import ast
import json
import os
import re
import runpy

import osoby_upravy
import zapis

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOUBORY = ("data/osoby.py", "data/zaznamy.json", "data/dokumenty.json", "data/stavby.py", "data/web.json", "data/opravy.jsonl")
VYPADNE = ("sex", "otec", "matka", "partner", "v", "rel")   # položka v P tahle pole nemá
KOREN = re.compile(r'"koren"\s*:\s*\[[^\]]*\]')


def je_presun(z):
    return isinstance(z, dict) and ("povys" in z or "smaz" in z)


def _cesta(rel):
    return os.path.join(ROOT, *rel.split("/"))


def _text(rel):
    if not os.path.exists(_cesta(rel)):
        return ""
    with open(_cesta(rel), encoding="utf-8-sig") as f:
        return f.read()


def _json(rel):
    try:
        return json.loads(_text(rel) or "[]")
    except ValueError:
        return []


def odkazy(klic, ns):
    """Kde se na osobu odkazuje (číslo z P, nebo zkratka z RODINA) – seznam popisů; její vlastní položka se nepočítá."""
    out = []
    je = lambda v: type(v) is type(klic) and v == klic
    for skupina in ("P", "RODINA"):
        for k, o in (ns.get(skupina) or {}).items():
            if not je(k):
                for pole in ("otec", "matka", "partner"):
                    v = o.get(pole)
                    if any(je(x) for x in (v if isinstance(v, list) else [v])):
                        out.append(f"{skupina} {k}: {pole}")
    out += [f"PARTNERI {p.get('a')} – {p.get('b')}" for p in ns.get("PARTNERI") or [] if je(p.get("a")) or je(p.get("b"))]
    out += [f"ISSUES „{i.get('otazka')}“" for i in ns.get("ISSUES") or [] if isinstance(i, dict) and je(i.get("k"))]
    out += [f"SIDE „{s.get('n')}“" for s in ns.get("SIDE") or [] if je(s.get("k"))]
    out += [f"SAME {a}: {b}" for a, b in (ns.get("SAME") or {}).items() if je(a) or je(b)]
    if isinstance(klic, int):
        if klic in (ns.get("LINES") or {}):
            out.append(f"LINES {klic}")
        out += [f"rodič {k} v P" for k in (2 * klic, 2 * klic + 1) if k in (ns.get("P") or {})]
    for z in _json("data/zaznamy.json"):
        if any(isinstance(u, dict) and str(u.get("osoba")) == str(klic) for u in z.get("ucastnici") or []):
            out.append(f"účastník zápisu {z.get('klic')}")
    for d in _json("data/dokumenty.json"):
        if any(je(x) for pole in ("osoby", "rc", "zacerneno") for x in d.get(pole) or []):
            out.append(f"dokument {d.get('img')}")
    if os.path.exists(_cesta("data/stavby.py")):
        for dum, s in (runpy.run_path(_cesta("data/stavby.py")).get("D") or {}).items():
            if any(je(it.get("os")) for kat in ("drzitele", "obyvatele") for it in s.get(kat, [])):
                out.append(f"stavba {dum}")
    web = _json("data/web.json")
    for p in (web.get("pristupy") or []) if isinstance(web, dict) else []:
        if any(je(x) for x in p.get("koren") or []):
            out.append(f"web.json přístup „{p.get('nazev')}“: koren")
    return out


def over(z, kde, ns):
    """(chyby, plán) pro jedno smazání nebo povýšení."""
    skupina, klic = z.get("skupina", "P"), z.get("klic")
    povys = "povys" in z
    nezname = sorted(set(z) - {"soubor", "skupina", "klic", "povys" if povys else "smaz"})
    if nezname:
        return [f"{kde}: povýšení a smazání nemají další pole ({', '.join(nezname)}); úpravy dej do samostatné dávky"], None
    if skupina not in ("P", "RODINA") or not isinstance(klic, (int, str)) or klic not in (ns.get(skupina) or {}):
        return [f"{kde}: osoba {klic!r} v {skupina} není (skupina P nebo RODINA)"], None
    stara = dict(ns[skupina][klic])
    if not povys:
        if z["smaz"] is not True:
            return [f"{kde}: smaz jen true"], None
        kde_je = odkazy(klic, ns)
        if kde_je:
            return [f"{kde}: osobu {klic} nejde smazat, odkazuje na ni: {'; '.join(kde_je)} – odkazy nejdřív zruš"], None
        return [], {"soubor": "osoby", "akce": "smaz", "skupina": skupina, "klic": klic,
                    "pole": {"osoba": {"bylo": stara, "je": None}}}
    cil = z["povys"]
    if skupina != "RODINA":
        return [f"{kde}: povýšit jde jen osobu z RODINA"], None
    if not (isinstance(cil, int) and not isinstance(cil, bool) and cil >= 2):
        return [f"{kde}: povys je číslo předka (od 2)"], None
    if cil in (ns.get("P") or {}) or cil in (ns.get("SAME") or {}):
        return [f"{kde}: číslo {cil} už je obsazené"], None
    ch = []
    if stara.get("sex") in ("M", "F") and stara["sex"] != ("F" if cil % 2 else "M"):
        ch.append(f"{kde}: sudé číslo je otec, liché matka – {klic} má sex {stara['sex']}")
    for pole, ma_byt in (("otec", 2 * cil), ("matka", 2 * cil + 1)):
        if isinstance(stara.get(pole), int) and stara[pole] != ma_byt:
            ch.append(f"{kde}: {pole} osoby je č. {stara[pole]}, u čísla {cil} by to bylo č. {ma_byt}")
    if ch:
        return ch, None
    nova = {p: v for p, v in stara.items() if p not in VYPADNE}
    nova.setdefault("y", "")
    return [], {"soubor": "osoby", "akce": "povys", "skupina": skupina, "klic": klic, "cil": cil,
                "pole": {"osoba": {"bylo": stara, "je": nova}}}


def poznamky(plan, ns):
    """Co po povýšení zkontrolovat nebo doplnit (vypsat uživateli)."""
    stara, cil, klic = plan["pole"]["osoba"]["bylo"], plan["cil"], plan["klic"]
    out = []
    for pole, ma_byt in (("otec", 2 * cil), ("matka", 2 * cil + 1)):
        if isinstance(stara.get(pole), str):
            out.append(f"{pole} „{stara[pole]}“: povyš ho na {ma_byt} (jinak zůstane bez vazby)")
    vypadlo = {p: stara[p] for p in VYPADNE if stara.get(p) not in (None, "", [])}
    if vypadlo:
        out.append("z položky vypadla pole " + ", ".join(f"{p}={v!r}" for p, v in vypadlo.items()))
    if cil // 2 > 1 and cil // 2 not in (ns.get("P") or {}):
        out.append(f"v P chybí dítě č. {cil // 2}")
    denik = [x for x in _text("data/denik.jsonl").splitlines() if f'"{klic}"' in x]
    if denik:
        out.append(f"{len(denik)} záznamů deníku dál uvádí „{klic}“ (deník se nepřepisuje)")
    out.append("zkontroluj texty (čísla osob, odkazy /osoba/<slug>/) – po sestavení webu je projde kontrola_webu.py")
    return out


def _nahrad_retezce(text, stare, nove):
    """Nahradí v pythonovském souboru textové literály rovné `stare` literálem `nove`."""
    uzly = [u for u in ast.walk(ast.parse(text)) if isinstance(u, ast.Constant) and u.value == stare]
    for u in sorted(uzly, key=lambda u: (u.lineno, u.col_offset), reverse=True):
        a, b = osoby_upravy._pozice(text, u), osoby_upravy._pozice(text, u, konec=True)
        text = text[:a] + nove + text[b:]
    return text


def _zapis_text(rel, text):
    with open(_cesta(rel), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def proved(plan):
    klic, skupina = plan["klic"], plan["skupina"]
    text = osoby_upravy.smaz_osobu(_text("data/osoby.py"), skupina, klic)
    if plan["akce"] == "povys":
        cil = plan["cil"]
        text = _nahrad_retezce(text, klic, str(cil))
        text = osoby_upravy.uloz_osobu(text, "P", cil, plan["pole"]["osoba"]["je"])
        for z in _json("data/zaznamy.json"):
            u = z.get("ucastnici") or []
            if any(x.get("osoba") == klic for x in u):
                zapis.zapis("zaznamy", z["klic"], {"ucastnici": [dict(x, osoba=str(cil)) if x.get("osoba") == klic else x
                                                                 for x in u]}, sloucit=True)
        for d in _json("data/dokumenty.json"):
            zmena = {p: [cil if x == klic else x for x in d[p]] for p in ("osoby", "rc", "zacerneno") if klic in (d.get(p) or [])}
            if zmena:
                zapis.zapis("dokumenty", d["img"], zmena, sloucit=True)
        stavby = _text("data/stavby.py")
        if stavby and (novy := _nahrad_retezce(stavby, klic, str(cil))) != stavby:
            compile(novy, "data/stavby.py", "exec")
            _zapis_text("data/stavby.py", novy)
        web = _text("data/web.json")
        novy = KOREN.sub(lambda m: m.group(0).replace(json.dumps(klic, ensure_ascii=False), str(cil)), web)
        if novy != web:
            _zapis_text("data/web.json", novy)
    compile(text, "data/osoby.py", "exec")
    _zapis_text("data/osoby.py", text)
