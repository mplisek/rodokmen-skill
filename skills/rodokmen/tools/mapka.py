#!/usr/bin/env python3
"""Mapka na stránce osoby: narození, sňatek, bydliště, úmrtí a hrob podle údajů osoby (volá export_web.py).

Bydliště jen z vět o osobě samé: kde je řeč o příbuzném, kmotrovi, svědkovi nebo cizí události, místo se vynechá
(radši méně míst než cizí). Převzato z forku mosladil/rodokmen-skill (MIT; podle patche Adama Haunera, #353 originálu).
"""
import re

_JMENO = r"[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]\w+"
PANSTVI = re.compile(r"\b(?:panství|vrchnost\w*|mimo|(?:pán[ůa]|hraběte|hrabat|knížete|knížat)\s+ze?|(?:domovsk\w+|příslušn\w+)(?:\s+\w+)?(?:\s+(?:do|k|v|ve|z|ze))?)\s+$", re.I)
PRIBUZNY = re.compile(r"^\s*(syn|dcera|vnuk|vnučka|bratr|sestra|otec|matka|nevlastní|rodiče|děti|dítě)\b", re.I)
ZNACKA = re.compile(r"^\s*(?:\d\.?\s*|(?:velmi|nejspíš|pravděpodobně|snad|asi|podruhé|potřetí)\s+)*([*×⚭†])", re.I)
SLOVY = re.compile(r"^(\s*)(?:(narozena?)|zemřela?)(?=\s+(?:\d|asi\b|před\b|po\b|kolem\b|ve?\b))", re.I)   # „narozen v X“, „zemřela 1850 v X“
UDALOST_JINEHO = re.compile(r"^\s*(?:křest|narození|sňatek|svatba|úmrtí|pohřeb)\s+(?:syn|dcer|vnu|bratr|sest|otc|matk|manžel|dít|dět)", re.I)
PRIDAVNE = re.compile(r"\w*[scčš]k(?:ý|á|é|ého|ému|ém|ou|ých|ým|ými)\b")   # „u Jana Chlumského“ není obec Chlum
POHREB = re.compile(r"\bpohř(?:ben[aoy]?|eb)\b[^,;]*|\b(?:urna )?uložen[ay]?\s+\d[^;]*", re.I)
CIZI_VETA = re.compile(
    r"\b(?:syn|dcer|dět[ie]|dítě|vnu[kč]|vnouč|rodič|ot(?:ec|ce)|matk|mat(?:eř|ce)|brat[rř]|sest[rř]|sourozen|manžel|muž\b|muže|žen[aouy]\b|vdov[aouě]?\s+po|"
    r"nevlastní|tchán|tchyn|zeť|zet[ěi]|švagr|strý|tet[ay]|neteř|synov|bratran|děd|bab|nevěst|ženich|sňat|svatb|oddá|oddac|ohlášk|"
    r"provd|vdala|vdáv|oženil|kmot|svěd|křest|křt|pokřt|naroz|zemřel|úmrt|pohř|zaopat|mimo|původ|domovsk|příslušn|panstv|poddan|farnost|když|brala?\b|"
    r"psán|zapsán|rejstřík|jmenov|zmín|nenalezen|není|nejsou|nebyd|vylouč|nepotvrz|hypot|domněn|možná|může|jeho\b|její\b)", re.I)


def jen_nazev(text, m):
    """Shoda `m` je přídavné jméno v názvu knihy nebo území („v Bílé knize“, „Červené panství“), ne obec."""
    slovo = re.compile(r"\w*").match(text, m.end())
    return bool(re.search(r"(?:[ýáé]|ou|ém|ého|ým)$", text[m.start():slovo.end()])
                and re.compile(r"\s+(?:kni[hz]|matri[kc]|panstv|kraj)").match(text, slovo.end()))


def mapka_osoby(fakty, muz, geo, vlastni_text, cizi):
    """Místa života osoby: [{t: birth|marriage|home|death|grave, name, slug, lat, lon, text}]; geo = [(obec, výraz)],
    vlastni_text a cizi = pravidla mapy z export_web.py. Prázdné, když by na mapce bylo jen jedno místo."""
    def obce(text):
        zavorky = re.sub(r"\([^()]*\)?", lambda m: " " * len(m.group()), text)
        out, konec = [], -1
        for a, _, b, m, pl in sorted(((m.start(), -m.end(), m.end(), m, pl) for pl, rx in geo for m in rx.finditer(zavorky)),
                                     key=lambda h: h[:3]):
            if text[b:b + 1].isalpha() and PRIDAVNE.match(text, max(a, b - 2)):
                continue
            if a >= konec and not cizi.search(text[:a]) and not PANSTVI.search(text[:a]) and not jen_nazev(text, m):   # překryv: delší název vyhrává
                out.append((a, pl))
                konec = b
        return out

    body = {}
    def pridej(t, pl, udaj):
        body.setdefault((t, pl["slug"]), dict(t=t, name=pl["name"], slug=pl["slug"], lat=pl["lat"], lon=pl["lon"], text=udaj.strip()))

    casti = []
    for f in fakty:   # další sňatek uvnitř údaje („tovaryš, × 1800 Holice, Anna“) je samostatná událost; u příbuzných ne
        if UDALOST_JINEHO.match(f):
            continue
        dil = [f] if PRIBUZNY.match(f) else re.split(r"(?<=[;,])\s*(?=(?:\d\.\s*)?×\s*(?:\d|asi\b|před\b|po\b))", f)
        casti += [(SLOVY.sub(lambda m: m[1] + ("*" if m[2] else "†"), d), f) for d in dil]
    for cast, f in casti:
        zn = ZNACKA.match(cast)
        cisty = vlastni_text([cast], muz)
        hrob = POHREB.search(cisty)
        if hrob and (zn and zn.group(1) == "†" or not CIZI_VETA.search(cisty[:hrob.start()].replace("zemřel", ""))):   # jen obec ve větě o pohřbu, ne „pohřben v Dolanech, z Lhoty“
            for _, pl in obce(re.sub(r"\bze?\s+.*", "", hrob.group()))[-1:]:
                pridej("grave", pl, f)
        if zn:
            t = {"*": "birth", "†": "death"}.get(zn.group(1), "marriage")
            text = cisty[:hrob.start()] if hrob else cisty
            if t == "marriage":   # původ snoubenců („Marie Nová z Dolan“) není místo sňatku
                text = re.sub(r"\bze?\s+[^,;]*", "", text)
            if t == "marriage" and (doma := re.match(rf"\s*(?:\d\.\s*)?[×⚭]\s*{_JMENO}[^;]*?,\s*\w[^;,]*?\bve?\s+", text)):
                if not muz:   # „× Jan Nový, kovář v Holicích“ – za jménem je bydliště manžela, tedy i její; u muže služba nevěsty
                    for _, pl in [x for x in obce(text) if x[0] == doma.end()][:1]:
                        pridej("home", pl, f)
                continue
            veta = CIZI_VETA.search(text, zn.end()) if t != "birth" else re.search(r"\b(?:syn|dcera|rodiče|otec|matka)\b", text)
            for _, pl in obce(text[:veta.start()] if veta else text)[:1]:
                pridej(t, pl, f)
        elif re.match(r"(?:nejspíš |pravděpodobně )?(?:pokřtěn[ay]?|křest)\b", cast.strip(), re.I):
            veta = re.search(r"[;]|\b(?:syn|dcera|děti|dětí|rodiče|otec|matka|z|ze)\b", cisty)
            for _, pl in obce(cisty[:veta.start()] if veta else cisty)[:1]:
                pridej("birth", pl, f)
        elif not hrob:
            for veta in re.split(r"[;:]", re.sub(r"\([^()]*\)?", " ", cisty)):
                if PRIBUZNY.match(veta) or re.match(r"\s*vylouč", veta, re.I):
                    break   # další věty mluví o příbuzném nebo o zavržené možnosti
                jina = CIZI_VETA.search(veta)
                for _, pl in obce(veta[:jina.start()] if jina else veta):
                    pridej("home", pl, f)
                if jina:
                    break   # „1745 svatba …, dcera …“ – co je za středníkem, patří k téže události
    return list(body.values()) if len({(b["lat"], b["lon"]) for b in body.values()}) > 1 else []
