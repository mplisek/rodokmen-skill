"""Test tří upozornění v tools/kontrola.py: předek doložený přes slabší článek, sňatek jen s datem a jménem,
celý výčet s --vse. Vymyšlená rodina v dočasném projektu, nic nestahuje.

Z kořene repozitáře:
  python3 -I tests/kontrola/test_retez.py skills/rodokmen/tools/kontrola.py
"""
import json, os, shutil, subprocess, sys, tempfile

KONTROLA = os.path.abspath(sys.argv[1])
V = []


def kontrola(P, *volby, same={}, data={}):
    with tempfile.TemporaryDirectory(prefix="kontrola_retez_") as d:
        for s in ("data", "tools"):
            os.makedirs(os.path.join(d, s))
        for n in ("kontrola.py", "export_web.py", "chronologie.py", "kontrola_rodiny.py", "datumy.py", "obraz.py", "pohled.py", "ucastnici.py", "prikazy.py", "soubory.py", "jmena.py", "mista.py", "slusne.py"):   # fork: závislosti kontrola.py
            shutil.copy(os.path.join(os.path.dirname(KONTROLA), n), os.path.join(d, "tools"))
        with open(os.path.join(d, "data", "osoby.py"), "w", encoding="utf-8") as f:
            f.write(f"P = {P!r}\nSAME = {same!r}\n")
        for n, x in data.items():
            with open(os.path.join(d, "data", n), "w", encoding="utf-8") as f:
                json.dump(x, f, ensure_ascii=False)
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(d, "tools", "kontrola.py"), *volby],
                           capture_output=True, text=True, encoding="utf-8")
        return r.stdout + r.stderr


def check(nazev, ok, detail=""):
    V.append(bool(ok))
    print(("OK   " if ok else "CHYBA ") + nazev + ("" if ok else f"\n    {detail}"))


def osoba(n, st="doc", f=(), note=""):
    return dict(n=n, y="1700–1760", st=st, f=list(f), r=[], note=note)


RETEZ = {1: osoba("Jan Novák"), 2: osoba("Petr Novák"), 4: osoba("Josef Novák", "prob"), 8: osoba("Karel Novák"),
         9: osoba("Anna Malá", note="napojení pravděpodobné, vede přes 4"), 16: osoba("Václav Novák")}
v = kontrola(RETEZ)
check("předci nad pravděpodobným článkem jsou v jednom upozornění", "2 předků je doc" in v and "přes 4 (Josef Novák, prob): 8, 16" in v, v)
v = kontrola({**RETEZ, 8: dict(osoba("Karel Novák"), note="povoláním pravděpodobně kovář")})
check("nejisté povolání není nejistá vazba", "přes 4 (Josef Novák, prob): 8, 16" in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák"), 3: osoba("Marie Malá", "prob"), 4: osoba("Josef Novák")}, same={6: 4})
check("slabší článek i přes druhé místo ve stromu", "přes 3 (Marie Malá, prob): 4 (jako 6)" in v, v)
check("bez slabšího článku nic nehlásí", "slabší článek" not in kontrola({**RETEZ, 4: osoba("Josef Novák")}))

v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× květen 1789 Marie Malá"]), 3: osoba("Marie Malá")})
check("sňatek bez místa: měsíc není místo", "bez čárky" not in v and "není v mista.json" not in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× asi 1789, Anna Tichá (1. manželka)", "× 1792, Marie Malá"]),
              3: osoba("Marie Malá")})
check("čárka hned za datem: jméno první manželky není místo", "není v mista.json" not in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× 1849, Řetová, Marie Malá"]), 3: osoba("Marie Malá")})
check("neznámá obec za čárkou se hlásí", "není v mista.json" in v and "Řetová" in v, v)
v = kontrola({1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=["× květen 1789 Holice Marie Malá"]), 3: osoba("Marie Malá")})
check("sňatek s místem se hlásí dál", "→ „× květen 1789 Holice, Marie Malá“" in v, v)

MNOHO = {1: osoba("Jan Novák"), 2: osoba("Petr Novák", f=[f"* {1700 + i} Holice tuberkulóza" for i in range(7)])}
check("výčet se bez --vse zkrátí", kontrola(MNOHO).count("Holice, tuberkulóza") == 5 and "1706 Holice" not in kontrola(MNOHO))
v = kontrola(MNOHO, "--vse")
check("--vse vypíše celý výčet", v.count("Holice, tuberkulóza") == 7, v)

# rodiče a obce proti zápisům (tools/kontrola_rodiny.py)
RODINA = {1: osoba("Jan Novák"), 2: osoba("Petr Novák"), 3: osoba("Marie Malá"), 4: osoba("Josef Novák", f=["* 1700 Lhota", "syn Karla Nováka a Doroty"]),
          5: osoba("Eva Tichá", f=["* 1700 Lhota"]), 8: osoba("Karel Novák", f=["* 1700 Lhota", "† 1760 Dolany"])}
RODINA[2]["r"] = ["krest_petr"]
DATA = {"zaznamy.json": [dict(klic="krest_petr", druh="N", datum="1700", nazev="Křest – Petr Novák", shrnuti="Petr, syn Josefa Nováka a Anny")],
        "mista.json": {"Lhota": dict(re="Lhot", lat=50, lon=15), "Dolany": dict(re="Dolan", lat=50, lon=17)}}
v = kontrola(RODINA, data=DATA)
check("křest jmenuje jinou matku", "osoba 2: křest krest_petr jmenuje matku „Anny“, ve stromu je Eva Tichá" in v, v)
check("rodič z údaje chybí ve stromu", "osoba 4: údaj jmenuje matku „Doroty“, ve stromu chybí – založ osobu 9" in v and "jmenuje otce" not in v, v)
check("obec daleko od rodiny", "Dolany je daleko od ostatních obcí rodiny u předků 8 Karel Novák (143 km, „† 1760 Dolany“)" in v, v)
RODINA[2]["overeno"], RODINA[4]["overeno"] = {"matka-ve-krtu": "ověřeno"}, {"nezalozeni-rodice": "nejisté"}
for schvaleno in (["Dolany"], ["8 Dolany"]):
    v = kontrola(RODINA, data={**DATA, "web.json": {"mapa_daleko_schvaleno": schvaleno}})
    check(f"ověřené a schválené mlčí {schvaleno}", not any(x in v for x in ("jmenuje", "je daleko", "neznámé pravidlo")), v)

print(f"\n{sum(V)} z {len(V)} správně")
sys.exit(0 if all(V) else 1)
