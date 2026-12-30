#!/usr/bin/env python3
"""Místa předků pro mapu na webu (data/mista.json).

Použití:
  mista.py pridej "Název" ["regulární výraz"] ["dotaz pro vyhledání"]
      přidá obec; výraz se hledá v údajích osob (výchozí = prvních 5 písmen názvu, aby sedělo i skloňování),
      dotaz pro OpenStreetMap (výchozí = "Název, Česko", u projektu s většinou míst na Slovensku "Název, Slovensko";
      když nic nenajde, zkusí sousední země);
      historickou část obce, kterou mapa nezná, zadej jako celou obec; u víceznačných názvů (Podolí, Dub) přidej sousední obec:
      "Podolí, Odlochovice" – a ve výpisu vždy zkontroluj okres; malou osadu, kterou mapa pod sousední obcí nezná,
      nástroj najde jako sídlo toho jména nejblíž sousední obci
  mista.py pridej "Název" --souradnice 49.6512,15.2031
      malá osada, kterou OpenStreetMap nenajde: souřadnice zadáš sám (zjistíš je na mapy.cz nebo openstreetmap.org)
  mista.py smaz "Název"      odebere místo (nenalezené nové místo se samo neukládá)
  mista.py
      dohledá souřadnice u míst, která je ještě nemají (OpenStreetMap Nominatim, 1 dotaz za sekundu),
      a vypíše seznam. Když bod nesedí, opravte lat/lon v data/mista.json ručně.

Hledá jen sídla (featuretype=settlement); když najde jen něco jiného (bar, hřbitov, potok), napíše „POZOR: není obec“,
nic neuloží a vypíše příkaz, kterým to potvrdíš. Po přidání vypíše slova z faktů, která výraz chytá, a okres s krajem nového místa. Pod seznamem varuje i u nového bodu dál než VZDALENE_KM od všech ostatních míst – nejspíš jiná obec
stejného jména. Vystěhovalci (Chicago, Vídeň) varování dostanou taky, jen jednou při přidání; stačí ověřit adresu.

Položka může mít "hypoteza": true a "rod": <Kekulé 8–15> – pak se na mapě ukáže jako hypotéza bez osob.
"""
import collections, json, math, os, re, runpy, sys, time, urllib.error, urllib.parse, urllib.request
if {"-h", "--help"} & set(sys.argv[1:]):   # nápověda kdekoli v příkazu – „pridej --help“ by jinak založilo místo „--help“
    sys.exit(__doc__.strip())
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
from soubory import zapis_json   # bezpečný zápis dat celého souboru naráz (tools/soubory.py)  # noqa: E402
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "mista.json")


VZDALENE_KM = 50   # nový bod dál než tohle od všech ostatních míst projektu = asi jiná obec stejného jména


class Nedostupny(Exception):
    """Geokodér nejde použít (chyba serveru, síť) ani po druhém pokusu."""


def nominatim(par):
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(par)
    req = urllib.request.Request(url, headers={"User-Agent": "rodokmen-skill/1.0 (family genealogy map, occasional geocoding)"})
    for pokus in (1, 2):   # dočasná chyba serveru (5xx, 629 …) nebo sítě: jednou počkat a zkusit znovu
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.load(r)
            time.sleep(1.1)
            return res
        except urllib.error.HTTPError as e:
            if e.code == 429 or pokus == 2:   # 429 = příliš mnoho dotazů – znovu nezkoušet
                raise Nedostupny(f"HTTP {e.code}") from None
        except (urllib.error.URLError, OSError, ValueError) as e:
            if pokus == 2:
                raise Nedostupny(type(e).__name__) from None
        time.sleep(10)


SIDLA = {"city", "town", "village", "hamlet", "suburb", "quarter", "neighbourhood", "isolated_dwelling", "farm",
         "municipality", "borough", "cadastral_community"}   # typy ve třídě place; z boundary jen administrative (obce, katastry)
# place=locality chybí schválně: v OSM je to pojmenované neobydlené místo (pole, trať), ne sídlo


def je_sidlo(r):
    if r.get("class") == "place":
        return r.get("type") in SIDLA
    if (r.get("class"), r.get("type")) != ("boundary", "administrative"):
        return False
    if r.get("addresstype"):   # obec má „municipality“, „village“…; kraj „state“, okres „county“
        return r["addresstype"] in SIDLA | {"city_district"}
    return int(r.get("place_rank") or 0) >= 16


def vyber(res):
    """První sídlo jako (výsledek, True); bez sídla první výsledek (bar, ostrov, chráněné území…) s False.
    Bod sídla (place=village…) má přednost před hranicí obce: ta má bod uprostřed katastru a u obce s více částmi
    padne do jiné části nebo do pole (Plaňany → Blinka)."""
    obce = sorted((r for r in res if je_sidlo(r)), key=lambda r: r.get("class") != "place")
    return (obce[0], True) if obce else (res[0], False) if res else None


def bod_vsi(r):
    """Hranice obce, kterou OSM nemá propojenou s bodem vsi (chybí linked_place), má bod uprostřed katastru, i kilometry
    od vsi. Vrací (výsledek s bodem vsi, True), nebo (r, False), když ho uvnitř hranice nenajde."""
    if r.get("class") != "boundary" or "extratags" not in r or (r["extratags"] or {}).get("linked_place"):
        return r, True
    jih, sever, zapad, vychod = r["boundingbox"]
    nazev = r["display_name"].split(",")[0]
    for druh in ("village", "hamlet", "town"):   # samotný název vrátí zase jen hranici
        for x in nominatim({"q": f"{druh} {nazev}", "format": "json", "limit": 20, "bounded": 1,
                            "viewbox": f"{zapad},{sever},{vychod},{jih}"}):
            if x.get("class") == "place" and je_sidlo(x) and x["display_name"].split(",")[0] == nazev:
                return x, True
    return r, False


def geocode(q, zeme=None):
    """(lat, lon, adresa z OSM, je_obec, bod_je_ve_vsi); nejdřív jen sídla (featuretype=settlement), když nic, tak cokoli."""
    nalez = None
    for sidla in ({"featuretype": "settlement"}, {}):
        par = {"q": q, "format": "json", "limit": 5, "extratags": 1} | sidla | ({"countrycodes": zeme} if zeme else {})
        v = vyber(nominatim(par))
        if v and v[1]:
            nalez = v
            break
        nalez = nalez or v
    if not nalez:
        return None
    r, ve_vsi = bod_vsi(nalez[0]) if nalez[1] else (nalez[0], True)
    return round(float(r["lat"]), 4), round(float(r["lon"]), 4), r["display_name"], nalez[1], ve_vsi


ZEME_DOTAZU = {"česko", "česká republika", "czechia"}
OSADA_KM = 15   # osada hledaná podle sousední obce smí být nejvýš tak daleko


def poblizu(dotaz):
    """„Osada, Sousední obec“, kterou Nominatim jako celek nezná (osada nepatří pod tu obec): sídlo toho jména nejblíž
    sousední obci, do OSADA_KM. Vrací totéž co geocode, nebo None."""
    casti = [c.strip() for c in dotaz.split(",") if c.strip() and c.strip().casefold() not in ZEME_DOTAZU]
    if len(casti) < 2:
        return None

    def sidla(q):
        return [r for r in nominatim({"q": q, "format": "json", "limit": 20, "countrycodes": "cz"}) if je_sidlo(r)]

    sousede = sidla(casti[1])
    osady = sidla(casti[0]) if sousede else []
    km = lambda r, s: vzdalenost_km((float(r["lat"]), float(r["lon"])), (float(s["lat"]), float(s["lon"])))
    dvojice = [(km(r, s), i, r) for i, r in enumerate(osady) for s in sousede]
    if not dvojice or min(dvojice, key=lambda d: d[:2])[0] > OSADA_KM:
        return None
    r = min(dvojice, key=lambda d: d[:2])[2]
    return round(float(r["lat"]), 4), round(float(r["lon"]), 4), r["display_name"], True, True


def zachycene_tvary(vyraz):
    """Slova z faktů osob, která výraz místa chytí, s počtem: cizí obec nebo příjmení je tak vidět hned při přidání."""
    try:
        ns = runpy.run_path(os.path.join(os.path.dirname(OUT), "osoby.py"))
        rx = re.compile(vyraz)
    except Exception:  # noqa: BLE001 – chybná data i výraz hlásí kontrola.py
        return []
    tvary = collections.Counter()
    for o in [*(ns.get("P") or {}).values(), *(ns.get("RODINA") or {}).values()]:
        for f in o.get("f") or []:
            for m in rx.finditer(str(f)):
                if not m[0]:
                    continue
                zac = re.search(r"(?:[A-ZÁ-Ž]\w+ )?\w*$", f[:m.start()])[0]   # „Trhová Kamenice“, ne jen „Kamenice“
                tvary[zac + m[0] + re.match(r"\w*", f[m.end():])[0]] += 1
    return tvary.most_common()


def vzdalenost_km(a, b):
    """Vzdušná vzdálenost dvou bodů (lat, lon) v km (haversine)."""
    (f1, l1), (f2, l2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin((l2 - l1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def bod(e):
    """(lat, lon) jako čísla, nebo None, když souřadnice chybí, nejdou přečíst nebo jsou mimo rozsah ("50.1" projde)."""
    try:
        lat, lon = float(e["lat"]), float(e["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    return (lat, lon) if -90 <= lat <= 90 and -180 <= lon <= 180 else None   # NaN i nekonečno rozsahem neprojdou


def nejblizsi(name, cache):
    """(km, název) nejbližšího jiného místa s použitelnými souřadnicemi, nebo None."""
    a = bod(cache[name])
    d = [(vzdalenost_km(a, b), n) for n, o in cache.items() if n != name and (b := bod(o))] if a else []
    return min(d) if d else None


def uzemi(adresa):
    """Okres a kraj z adresy OpenStreetMap („…, okres Tábor, Jihočeský kraj, Česko“), jinak zbytek adresy bez názvu obce."""
    casti = [c.strip() for c in (adresa or "").split(",")]
    return ", ".join([c for c in casti if re.match(r"okres |Kraj ", c) or c.endswith(" kraj")] or casti[1:]) or "území neznámé"


def vychozi_zeme(cache):
    """Slovensko, když v něm leží většina už nalezených míst, jinak Česko (Kátov je v obou zemích)."""
    zeme = [e["osm"].rsplit(",", 1)[-1].strip() for e in cache.values() if e.get("osm")]
    return "Slovensko" if zeme.count("Slovensko") * 2 > len(zeme) else "Česko"


def main():
    cache = json.load(open(OUT, encoding="utf-8-sig")) if os.path.exists(OUT) else {}
    zeme = vychozi_zeme(cache)
    argv = sys.argv
    souradnice = None
    if "--souradnice" in argv:
        i = argv.index("--souradnice")
        m = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", argv[i + 1] if i + 1 < len(argv) else "")
        if not m or not (-90 <= float(m.group(1)) <= 90 and -180 <= float(m.group(2)) <= 180):
            sys.exit("--souradnice potřebuje zeměpisnou šířku a délku v desetinných stupních, např. --souradnice 49.6512,15.2031")
        souradnice = (round(float(m.group(1)), 4), round(float(m.group(2)), 4))
        sys.argv = argv = argv[:i] + argv[i + 2:]
    nezname = [x for x in argv[1:] if x.startswith("--")]
    if nezname:
        sys.exit(f"Neznámá volba {nezname[0]} – nic jsem nezměnil (mista.py --help).")
    if souradnice and argv[1:2] != ["pridej"]:
        sys.exit('--souradnice jen s „pridej“: mista.py pridej "Název" --souradnice 49.6512,15.2031')
    if argv[1:2] == ["pridej"]:   # „-x“ ani prázdný název není místo
        if not argv[2:] or not argv[2].strip():
            sys.exit('Chybí název obce – nic jsem nezměnil: mista.py pridej "Název"')
        if argv[2].startswith("-"):
            sys.exit(f"Neznámá volba {argv[2]} – nic jsem nezměnil (mista.py --help).")
    pridavane, puvodni = None, {}   # nové místo z tohoto spuštění; dosavadní podoba přidávaného místa
    if len(sys.argv) > 2 and sys.argv[1] == "pridej":
        name = sys.argv[2]
        stem = re.escape(name.split()[0][:5]) if len(name.split()) == 1 else re.escape(name)
        stare = cache.get(name, {})
        puvodni = {name: dict(stare)} if "lat" in stare else {}
        dotaz = sys.argv[4] if len(sys.argv) > 4 else stare.get("dotaz", f"{name}, {zeme}")
        pridavane = None if stare or souradnice else name
        cache[name] = dict(stare, re=sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else stare.get("re", stem),
                           dotaz=dotaz)
        if "lat" in stare and dotaz != stare.get("dotaz", f"{name}, Česko"):   # jiný dotaz = oprava místa → hledat znovu
            for k in ("lat", "lon", "osm"):
                cache[name].pop(k, None)
            print(f"přepočítávám: {name} (nový dotaz „{dotaz}“)")
        if souradnice:
            cache[name].update(lat=souradnice[0], lon=souradnice[1], osm="souřadnice zadané ručně")
    if sys.argv[1:2] == ["smaz"]:
        if len(sys.argv) != 3 or sys.argv[2] not in cache:
            sys.exit('mista.py smaz "Název" – název přesně jako ve výpisu; nic jsem nezměnil.')
        del cache[sys.argv[2]]
        zapis_json(OUT, cache)
        print(f"smazáno: {sys.argv[2]}")
        return

    pozor, nove = [], []   # varování se vypíšou až pod seznamem, aby se v něm neztratila
    def uloz():
        zapis_json(OUT, cache)

    for name, e in cache.items():
        if "lat" not in e:
            try:
                dotaz = e.get("dotaz") or f"{name}, {zeme}"
                g = geocode(dotaz)
                if not (g and g[3]) and (blizko := poblizu(e.get("dotaz") or "")):
                    g = blizko
                    pozor.append(f"PODLE SOUSEDNÍ OBCE: {name} → {g[2][:80]} – zkontroluj, že je to ono")
                tady = next((z for z in ("Česko", "Slovensko") if dotaz == f"{name}, {z}"), None)
                if not g and tady:   # výchozí dotaz: zkus sousední země
                    g = geocode(name, "sk,pl,at,de,hu" if tady == "Česko" else "cz,pl,at,hu,ua")
                    if g:
                        pozor.append(f"MIMO {tady.upper()}: {name} → {g[2][:80]} – zkontroluj, že je to ono")
            except (Nedostupny, slusne.Zastaveno) as chyba:   # hotová místa neztratit, jedna srozumitelná věta
                uloz()
                duvod = f" ({chyba})" if isinstance(chyba, Nedostupny) else ""
                sys.exit(f"Geokodér OpenStreetMap teď neodpovídá{duvod} – místa dohledaná do teď jsem uložil, zbytek "
                         f"zkus za chvíli znovu (od „{name}“). Malou osadu přidáš i bez něj: "
                         f'mista.py pridej "{name}" --souradnice <šířka>,<délka>')
            if g and g[3]:
                e["lat"], e["lon"], e["osm"] = g[:3]
                if not g[4]:
                    pozor.append(f"POZOR: {name} má bod uprostřed katastru, ne ve vsi (tu mapa nezná) – najdi ves na mapy.cz a zadej ji: "
                                 f'mista.py pridej "{name}" --souradnice <šířka>,<délka>')
                nove.append(name)
            elif g:   # hřbitov, bar, potok podobného jména: bez potvrzení neukládat
                pozor.append(f"POZOR: není obec, souřadnice neukládám: {name} → {g[2][:80]}. Je-li to opravdu ono: "
                             f'mista.py pridej "{name}" --souradnice {g[0]},{g[1]}')
            else:
                pozor.append(f"NENALEZENO: {name} – zkuste dotaz „Osada, Sousední obec“, nebo zadejte souřadnice: "
                             f'mista.py pridej "{name}" --souradnice <šířka>,<délka>')
    for name in nove:   # až po celé dávce, ať nezáleží na pořadí míst
        n = nejblizsi(name, cache)
        if n and n[0] > VZDALENE_KM:
            pozor.append(f"POZOR: {name} je {n[0]:.0f} km od nejbližšího místa ({n[1]}) – je to ono? {cache[name]['osm'][:80]}")
    if pridavane and "lat" not in cache.get(pridavane, {"lat": 0}):   # nenalezené nové místo v souboru nenechávat
        del cache[pridavane]
        pozor.append(f"Místo „{pridavane}“ jsem neuložil.")
    for n, e in puvodni.items():
        if "lat" not in cache[n]:   # nový dotaz nic použitelného nenašel: dosavadní bod neztratit
            cache[n] = e
            pozor.append(f"Místo „{n}“ zůstává, jak bylo.")
    uloz()
    for n, e in cache.items():
        print(f"{n:28} {str(e.get('lat', '?')):>8} {str(e.get('lon', '?')):>8}  hledá „{e.get('re')}“  {e.get('osm', '')[:60]}")
    if sys.argv[1:2] == ["pridej"] and sys.argv[2] in cache and (tvary := zachycene_tvary(cache[sys.argv[2]].get("re") or "")):
        print(f"Výraz „{cache[sys.argv[2]]['re']}“ zachytí ve faktech: " + ", ".join(f"{t} {n}×" for t, n in tvary[:40])
              + (" …" if len(tvary) > 40 else "") + " – je-li mezi nimi jiná obec nebo příjmení, zadej užší výraz (druhý parametr)")
    for name in nove:   # stejnojmenné obce se pletou nejčastěji, seznam nahoře adresu zkracuje
        n = nejblizsi(name, cache)
        print(f"NOVÉ MÍSTO: {name} → {uzemi(cache[name]['osm'])}" + (f"; {n[0]:.0f} km od místa {n[1]}" if n else "") + " – sedí okres?")
    for p in pozor:
        print(p)


if __name__ == "__main__":
    main()
