#!/usr/bin/env python3
"""Významné osobnosti rodokmenu: najde předky (a boční příbuzné) s výjimečným povoláním nebo postavením.

Použití: python3 -I tools/osobnosti.py [--vse]
Prochází data/osoby.py (P a SIDE): fakta (ne poznámky – ty popisují i rodiče) a ruční pole `vyz` (vlastní popis významnosti).
Vypíše je po kategoriích s tipy, kde hledat víc (noviny, ročenky, slovníky). --vse vypíše i slabé shody.
Stejný výběr (kromě slabých shod) dává export stránce /osobnosti/, ruční `vyz` má vždy přednost.
"""
import re
import runpy
import sys
from pathlib import Path

# kategorie: (název, regulární výraz začátků slov malými písmeny – „Kaplan“ s velkým je příjmení, tip kde hledat)
KATEGORIE = [
    ("Vzdělanci a duchovní", r"(farář|kaplan|kněz|děkan|vikář|kanovník|biskup|páter|učitel|řídící|kantor|profesor|ředitel(ka)? škol|doktor|lékař|ranhojič|chirurg|advokát|notář|soudce|inženýr|architekt|lékárn[ií]|studoval|absolvent|maturit|(JU|MU|Ph|RN)Dr\.|Ing\.)",
     "Katalogy duchovenstva (Catalogus cleri), školní výroční zprávy, Kramerius, NDK"),
    ("Vědci a vynálezci", r"(vědec|věd[ck]yně|badatel|vynález|astronom|chemi[kč]|fyzi[kč]|botani[kč]|přírodověd|historik|historička|archivář|akademik)",
     "Ottův slovník naučný, Biografický slovník českých zemí (biography.hiu.cas.cz)"),
    ("Umělci", r"(malíř(?! pokojů)|sochař|hudebn[ií]|muzikant|kapelník|varhaník|ředitel kůru|regenschori|skladatel|zpěvá|zpěvačka|herec|hereč|spisovatel|básn[ií]|fotograf|kreslíř|řezbář)",
     "Kramerius (noviny), Abart (databáze umělců), Český hudební slovník"),
    ("Funkcionáři a úředníci", r"(starost(a|ka|ou|ové)\b|purkmistr|rychtář|konšel|radní|poslan|senátor|úřední[kc]|správce|hejtman|purkrabí|důchodní|direktor|předsed|místopředsed|jednatel|četník|celník|poštmistr|přednosta)",
     "Úřední listy, Hof- und Staatshandbuch, schematismy, obecní kroniky"),
    ("Vojáci a důstojníci", r"(důstojník|poručík|nadporučík|setník|kapitán|major|plukovník|generál|šikovatel|legionář|vyznamenán)",
     "VÚA – kartotéky legionářů (legie100.com), kvalifikační listiny, Verlustliste"),
    ("Sportovci", r"(sportov(ec|kyně)|závodník|reprezentant|olympioni|mistr republiky|fotbalist|hokejist|lyžař|atlet|gymnast|cvičitel|člen(ka)? Sokola)",
     "Kramerius (sportovní rubriky), Sokolské věstníky, archivy klubů"),
    ("Podnikatelé a stavitelé", r"(továrník|majitel(ka)? továrny|podnikatel|velkostatkář|stavitel)",
     "Adresáře (Compass), živnostenské rejstříky, noviny"),
    ("Mistři, sedláci a obchodníci", r"(statkář|sedlák|mlynář|sládek|hostinsk|obchodn|kupec|mistr)",
     "Adresáře (Compass), živnostenské rejstříky, noviny"),
]
RX = [(n, re.compile(rx), tip) for n, rx, tip in KATEGORIE]
SLABE = {"Mistři, sedláci a obchodníci"}  # běžné na vsi: na webu nejsou (povolání ukazují Statistiky), tady jen s --vse
# co smí stát před povoláním, aby šlo o povolání té osoby: rok, „byl“, „bývalý“, „pravděpodobně“, přídavné jméno („školní učitel“)
PRED = re.compile(r"(?:(?:od|do|v|asi|kolem|při sňatku|roku|r\.|letech|\d{4}(?:\s?[–-]\s?\d{4})?:?|byla?|též|také|později|pak|nejdřív|dříve|jako|snad|pravděpodobně|vyučen[ýá]?|"
                  r"[a-zěščřžýáíéúůóňťď]+(?:ský|cký|ná|ný|ní|lý|lá|vý|vá|ská|cká))\s+)")
JEN_ROKY = re.compile(r"\((?![\d\s,–-]+\)|\?\))[^()]*\)")   # závorka s něčím jiným než roky (kniha, snímek, svědci) na web nepatří
JMENO_ZA = re.compile(r"[a-zěščřžýáíéúůóňťď]*\s+[A-ZĚŠČŘŽÝÁÍÉÚŮ][a-zěščřžýáíéúůóňťď]")   # „lékař Malý“ je někdo jiný než předek
O_JINEM = re.compile(r"\s*(?:[*×✕]|syn\b|dcer|sestr|brat[rř]|otec|matk|manžel|vdov|švagr|tch|kmotr|svěd|sňatek|křest|děti|vnu|zeť|snach|poprvé|podruhé)")


def kategorie(text):
    """[(kategorie, povolání, tip)] z jednoho faktu. Počítá se jen povolání té osoby na začátku úseku („školní učitel v Lhotě“,
    „mlynář a rychtář“), ne slovo uvnitř věty: kaplan, který oddával, okresní nemocnice ani „syn rychtáře“ sem nepatří."""
    if O_JINEM.match(text):
        return []
    while (kratsi := JEN_ROKY.sub("", text)) != text:
        text = kratsi
    out = []
    for i, usek in enumerate(re.split(r"\s*[,;](?![^()]*\))\s*|\s+a\s+", text)):
        if (i == 0 and text.lstrip().startswith("†")) or O_JINEM.match(usek):
            continue
        od = 0
        while od is not None:   # slovo po slově, dokud stojí před povoláním jen to, co tam smí být („městský radní“)
            shoda = next(((n, " ".join(usek.split()), tip) for n, rx, tip in RX
                          if (m := rx.match(usek, od)) and not JMENO_ZA.match(usek, m.end())), None)
            if shoda:
                out.append(shoda)
                break
            dal = PRED.match(usek, od)
            od = dal.end() if dal else None
    return out


def obor(fakta):
    """(kategorie, povolání) pro stránku Osobnosti: první silná shoda ve faktech osoby, jinak None. Volá ji export_web.py."""
    return next(((n, slovo) for f in fakta for n, slovo, _ in kategorie(f) if n not in SLABE), None)


def main():
    vse = "--vse" in sys.argv
    d = runpy.run_path(str(Path("data/osoby.py")))
    kandidati = []
    for k, p in sorted(d.get("P", {}).items()):
        kandidati.append((f"{k:>4}", p.get("n", "?"), p.get("y", ""), p.get("vyz", ""), p.get("f", [])))   # jen fakta; poznámky zmiňují i rodiče
    for s in d.get("SIDE", []):
        kandidati.append((f"s{s.get('k', '?')}", s.get("n", "?"), "", s.get("vyz", ""), [s.get("t", "")]))

    po_kat = {}
    for cis, jm, y, vyz, fakta in kandidati:
        if vyz:
            po_kat.setdefault("Ručně označení (vyz)", []).append((cis, jm, y, vyz))
            continue
        for n, slovo in dict((n, slovo) for f in fakta for n, slovo, _ in kategorie(f)).items():
            if n not in SLABE or vse:
                po_kat.setdefault(n, []).append((cis, jm, y, slovo[:110]))
    if not po_kat:
        print("Žádný předek s výjimečným povoláním zatím v datech není.")
        return
    tipy = {n: tip for n, _, tip in KATEGORIE}
    for n, lidi in po_kat.items():
        print(f"\n## {n} ({len(lidi)})")
        if n in tipy:
            print(f"   kde hledat víc: {tipy[n]}")
        for cis, jm, y, co in lidi:
            print(f" {cis}  {jm} {y}: {co}")
    print("\nJen náměty podle slov v datech. Ověř v zápisu; potvrzeným doplň do osoby pole vyz=\"krátký popis\" (pak jsou na webu nahoře).")


if __name__ == "__main__":
    main()
