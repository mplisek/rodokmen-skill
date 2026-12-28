#!/usr/bin/env python3
"""Stažení snímku matriky z portálu ARON (SOA Zámrsk, aron.vychodoceskearchivy.cz).

Použití:
  aron_img.py <apu_id> <snimek> [uroven] [vystup.jpg] [x0,y0,x1,y1]
      uroven: 0 = plné rozlišení (výchozí, na čtení), 1 = polovina, 2 = čtvrtina (jen na orientaci)
      x0,y0,x1,y1: jen výřez (zlomky 0..1 celé stránky)
      Stahuje celý sken jedním požadavkem (jako tlačítko „stáhnout“ v ARONu) a výřez i zmenšení dělá z disku;
      sken se uloží do sdílené mezipaměti (tools/cache.py), další výřezy téže stránky už na archiv nejdou.
      Když sken nejde stáhnout, vezme dlaždice (pomalejší, desítky požadavků).
  aron_img.py <apu_id> info          -> název svazku a počet snímků
  aron_img.py <apu_id> link <n>      -> trvalý odkaz na snímek n v prohlížeči ARON (pole "odkaz" v zaznamy.json)
  aron_img.py <apu_id> svazek        -> zapíše svazek do data/svazky.json (klíč = prvních 8 znaků apu_id)
  aron_img.py odkazy [--opravit]     -> najde v data/ odkazy z dřívějšího `link`, které otevřou knihu na prvním
                                        snímku (id souboru PUBLISHED); s --opravit je přepíše na správný snímek (TILE)
                                        (totéž jako `opravit-odkazy [--zapsat]` z originálu)

Popis svazků se ukládá do pracovni/.cache_aron/<apu_id>.json (ve složce projektu).
"""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); from prikazy import prikaz  # noqa: E402 – příkazy podle systému (tools/prikazy.py)
import glob, http.client, json, math, os, re, shutil, ssl, subprocess, sys, tempfile, time, urllib.error, urllib.request
import concurrent.futures as cf
import xml.etree.ElementTree as ET
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import slusne  # noqa: E402 – brzda proti zablokování archivem (společný limit dotazů, tools/slusne.py)
import cache  # noqa: E402 – výřez a zmenšení z uloženého skenu
for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8 (cp1250 neumí třeba „→“)
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

API = "https://aron.vychodoceskearchivy.cz/api/aron"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "pracovni", ".cache_aron")


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I nepřidává složku skriptu
from obraz import magick   # společný hledač ImageMagicku (tools/obraz.py)
from soubory import opakuj, presun, zapis_json   # bezpečný zápis dat celého souboru naráz (tools/soubory.py)


def get(url, binary=False, tries=4):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                data = r.read()
            return data if binary else data.decode("utf-8")
        except (OSError, http.client.HTTPException):   # i useknutý přenos (IncompleteRead)
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def volume(apu_id):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, apu_id + ".json")
    if not os.path.exists(path):
        data = get(f"{API}/apu/{apu_id}")
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(data)
        presun(tmp, path)  # atomic, safe when several processes fetch the same volume
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def cele_apu(apu):
    """Celé apu_id i ze zkratky (prvních 8 znaků – klíč v data/svazky.json): z odkazu svazku, nebo z mezipaměti popisů.
    Bez sítě; neznámá zkratka skončí s radou (ARON by na ni odpověděl jen HTTP 404)."""
    if not re.fullmatch(r"[0-9a-f]{8}", apu):
        if re.fullmatch(r"[0-9a-f-]{1,35}", apu):   # useknuté id: ARON by řekl jen „svazek není“
            sys.exit(f"Id „{apu}“ není celé apu_id (36 znaků) ani zkratka z prvních 8 znaků – zkopíruj celé id z aron_search.py.")
        return apu
    nalez = set()
    try:
        with open(os.path.join(ROOT, "data", "svazky.json"), encoding="utf-8-sig") as f:
            m = re.search(r"/apu/(" + apu + r"-[0-9a-f-]{27})", str((json.load(f).get(apu) or {}).get("url", "")))
        nalez |= {m.group(1)} if m else set()
    except (OSError, ValueError, AttributeError):
        pass
    nalez |= {os.path.basename(p)[:-5] for p in glob.glob(os.path.join(CACHE, apu + "-*.json"))}
    if len(nalez) != 1:
        sys.exit(f"Zkrácené id {apu} neumím doplnit (v data/svazky.json ani v pracovni/.cache_aron/ k němu není jedno celé "
                 "apu_id) – zadej celé id z aron_search.py.")
    return nalez.pop()


def velikost(path):
    """„Š×V px“ uloženého obrázku (po zmenšení a výřezu), nebo prázdný text, když nejde zjistit."""
    r = subprocess.run([magick(), path + "[0]", "-format", "%w×%h px", "info:"], capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip() if r.returncode == 0 else ""


def tiles_by_order(vol):
    out = {}
    for dao in vol.get("digitalObjects", []):
        for f in dao["files"]:
            if f["type"] == "TILE":
                out[f["order"]] = f["referencedFile"]
    return out


def uroven_dlazdic(uroven, zadana, crop):
    """Úroveň pro stahování dlaždic (záloha, když nejde celý sken). Celá stránka v plném rozlišení by byla asi
    čtyřikrát víc pomalých požadavků než poloviční, proto bez výslovně zadané úrovně a bez výřezu jde o poloviční."""
    return uroven if zadana or crop else max(uroven, 1)


def fetch_image(dzi_url, level_offset=1, out="page.jpg", crop=None):
    MAGICK = magick()
    dzi = ET.fromstring(get(dzi_url))
    ns = {"d": "http://schemas.microsoft.com/deepzoom/2009"}
    ts = int(dzi.get("TileSize"))
    ov = int(dzi.get("Overlap"))
    size = dzi.find("d:Size", ns)
    W, H = int(size.get("Width")), int(size.get("Height"))
    maxlevel = math.ceil(math.log2(max(W, H)))
    level = maxlevel - level_offset
    scale = 2 ** level_offset
    w, h = math.ceil(W / scale), math.ceil(H / scale)
    cols, rows = math.ceil(w / ts), math.ceil(h / ts)
    c0, r0, c1, r1 = 0, 0, cols - 1, rows - 1
    if crop:
        x0, y0, x1, y1 = crop
        c0, c1 = int(x0 * w // ts), min(cols - 1, int(x1 * w // ts))
        r0, r1 = int(y0 * h // ts), min(rows - 1, int(y1 * h // ts))
    base = dzi_url[: -len(".dzi")] + "_files"
    tmp = tempfile.mkdtemp(prefix="aron_")
    try:
        jobs = []
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                jobs.append((c, r, f"{base}/{level}/{c}_{r}.jpg", os.path.join(tmp, f"{c}_{r}.jpg")))

        def dl(job):
            c, r, url, p = job
            with open(p, "wb") as f:
                f.write(get(url, binary=True, tries=6))
            return job

        # 4 vlákna: brzda pustí 10 obrázků za s i tak a víc souběžných dotazů na macOS shazuje překlad adres
        # (URLError [Errno 8] nodename nor servname) u plného rozlišení
        with cf.ThreadPoolExecutor(4) as ex:
            list(ex.map(dl, jobs))
        # a tile with c > 0 (r > 0) carries `ov` extra pixels on its left (top) edge;
        # crop every tile to its own ts x ts cell, then append rows and columns
        # po řádcích: jeden příkaz na celou stránku by na Windows přesáhl limit délky příkazové řádky (32 767 znaků)
        row_files = []
        for r in range(r0, r1 + 1):
            args = [MAGICK]
            for c in range(c0, c1 + 1):
                p = os.path.join(tmp, f"{c}_{r}.jpg")
                cw, ch = min(ts, w - c * ts), min(ts, h - r * ts)
                ox, oy = (ov if c > 0 else 0), (ov if r > 0 else 0)
                args += ["(", p, "-crop", f"{cw}x{ch}+{ox}+{oy}", "+repage", ")"]
            row_files.append(os.path.join(tmp, f"row_{r}.miff"))   # MIFF zachová vlastnosti JPEG (podvzorkování barev)
            subprocess.run(args + ["+append", row_files[-1]], check=True)
        subprocess.run([MAGICK, *row_files, "-append", "-quality", "88", out], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)   # uklidit i při chybě stahování nebo magick
    return out, (W, H)


def sken(vol, n):
    """Celý sken snímku n (soubor PUBLISHED) jedním požadavkem; None, když ve svazku není."""
    for dao in vol.get("digitalObjects", []):
        for f in dao.get("files", []):
            if f.get("type") == "PUBLISHED" and f.get("order") == n:
                return f"{API}/referencedfiles/{f['id']}"
    return None


def fetch_sken(url, level_offset=1, out="page.jpg", crop=None):
    """Stáhne celý sken a z disku udělá výřez a zmenšení. Vrátí (out, (W, H)), nebo None (pak dlaždice)."""
    M = magick()
    data = get(url, binary=True)
    if cache.pripona(data) != ".jpg" or not cache.cely(data):
        return None
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = f"{out}.{os.getpid()}.sken.jpg"
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        r = subprocess.run([M, tmp + "[0]", "-format", "%w %h", "info:"], capture_output=True, text=True)
        W, H = map(int, r.stdout.split())
        if level_offset == 0 and not crop:
            presun(tmp, out)   # plné rozlišení: původní sken beze změny (bez dalšího ukládání JPEG)
        elif not cache.odvod(tmp, out, crop, 2 ** level_offset):
            return None
    except ValueError:
        return None
    finally:
        if os.path.exists(tmp):
            try:
                opakuj(os.remove, tmp)   # Windows: soubor chvíli drží antivirus nebo doznívající magick
            except OSError as e:   # snímek je hotový, kvůli úklidu se práce nezastaví
                print(f"dočasný soubor {tmp} nejde smazat ({e}), smaž ho později", file=sys.stderr)
    return out, (W, H)


def vychozi_vystup(apu, n):
    """Bez zadaného výstupu jde snímek do pracovni/snimky/ projektu, nikdy do aktuální složky (kořen repozitáře, veřejné složky webu)."""
    return os.path.join(ROOT, "pracovni", "snimky", f"{apu[:8]}_{n:04d}.jpg")


def bez_snimku(vol, tiles, n):
    """Snímek n ve svazku není: srozumitelná hláška místo KeyError."""
    if not tiles:
        sys.exit(f"Svazek „{vol.get('name', '')}“ nemá v ARONu zveřejněné snímky (scans: 0) – zkus jiný svazek fary "
                 "(bývá i samostatný rejstřík nebo druhopis), nebo ho najdi v prohlížeči ARON.")
    sys.exit(f"Snímek {n} ve svazku není – svazek má snímky {min(tiles)}–{max(tiles)} (aron_img.py <apu_id> info).")


SIT = (urllib.error.URLError, ssl.SSLError, ConnectionError, TimeoutError, http.client.HTTPException)   # chyby sítě (ne místních souborů)


def chyba_archivu(e):
    """Výpadek na straně ARONu (certifikát, jiná stránka místo snímku, server neodpovídá): hláška místo tracebacku."""
    duvod = getattr(e, "reason", e)
    if isinstance(duvod, ssl.SSLError) or isinstance(e, ET.ParseError):
        sys.exit("ARON: obrázkový server má neplatný certifikát nebo místo snímku vrací jinou stránku – chyba na straně "
                 f"archivu ({type(duvod).__name__}). Zkus to později; info a link fungují dál, svazky jde plánovat. "
                 "Kontrolu certifikátu nevypínej.")
    if isinstance(e, urllib.error.HTTPError):
        sys.exit(f"ARON vrátil chybu HTTP {e.code} – chyba na straně archivu, zkus to později.")
    sys.exit(f"ARON neodpovídá ({duvod}) – zkus to později.")
ODKAZ = re.compile(r"aron\.vychodoceskearchivy\.cz/apu/([0-9a-f-]{36})/dao/([0-9a-f-]{36})/file/([0-9a-f-]{36})")
PRIORITA = ("TILE", "PUBLISHED", "THUMBNAIL")   # který soubor snímku otevře prohlížeč ARON jako ten správný


def soubor_snimku(dao, n):
    """Soubor, jehož id patří do odkazu na snímek n: TILE, jinak PUBLISHED, jinak THUMBNAIL (None, když snímek není)."""
    return next((f for typ in PRIORITA for f in dao.get("files", []) if f.get("type") == typ and f.get("order") == n), None)


def najdi_snimek(vol, n):
    """(digitální objekt, soubor) pro odkaz na snímek n v celém svazku; dlaždice bývají v jiném objektu než PUBLISHED."""
    nalezy = [(d, f) for d in vol.get("digitalObjects") or [] if (f := soubor_snimku(d, n))]
    return min(nalezy, key=lambda x: PRIORITA.index(x[1]["type"]), default=(None, None))


def oprav_odkazy(opravit):
    """Odkazy na snímek v data/*.json a data/*.md, jejichž id souboru není to, které dnes dává `link` (u svazků
    s dlaždicemi TILE), otevřou knihu na jiném snímku. Nahradí id v těchto odkazech; zbytek souborů zůstane beze změny.
    Odkaz, který dnes dává `link` (i PUBLISHED nebo THUMBNAIL u svazků bez dlaždic), je správný."""
    soubory = sorted(glob.glob(os.path.join(ROOT, "data", "*.json")) + glob.glob(os.path.join(ROOT, "data", "*.md")))
    texty = {}
    for p in soubory:
        with open(p, encoding="utf-8", newline="") as f:   # newline="": konce řádků zůstanou, jak jsou
            texty[p] = f.read()
    nahrady, nezname, dobre = {}, [], 0
    for apu, dao_id, file_id in sorted({m.groups() for t in texty.values() for m in ODKAZ.finditer(t)}):
        adresa = f"…/apu/{apu}/dao/{dao_id}/file/{file_id}"
        try:
            vol = volume(apu)
        except urllib.error.HTTPError as e:
            nezname.append(f"{adresa} (svazek: HTTP {e.code})")
            continue
        except SIT + (ValueError,) as e:
            nezname.append(f"{adresa} (svazek nejde načíst: {getattr(e, 'reason', e)})")
            continue
        daos = vol.get("digitalObjects") or []
        dao, f = next(((d, f) for d in daos if d["id"] == dao_id for f in d.get("files", []) if f["id"] == file_id), ({}, None))
        spravny, cil = f and soubor_snimku(dao, f["order"]), dao_id
        if f and (jinde := najdi_snimek(vol, f["order"]))[1]["type"] == "TILE" != spravny["type"]:
            spravny, cil = jinde[1], jinde[0]["id"]
        if not f:
            nezname.append(adresa)
        elif f["type"] == spravny["type"]:
            dobre += 1
        else:
            nahrady[(apu, dao_id, file_id)] = (cil, spravny["id"])
    zmenene = {}
    for p, t in texty.items():
        kolik = []

        def nahrad(m):
            novy = nahrady.get(m.groups())
            if not novy:
                return m.group(0)
            kolik.append(1)
            zacatek = m.group(0)[:m.start(2) - m.start(0)]   # jen id uvnitř odkazu, ne stejný řetězec jinde v textu
            return f"{zacatek}{novy[0]}/file/{novy[1]}"
        nove = ODKAZ.sub(nahrad, t)
        if nove != t:
            zmenene[p] = (nove, len(kolik))
    print(f"odkazy na snímky ARON: {dobre + len(nahrady) + len(nezname)} různých, správně {dobre}, "
          f"na jiný snímek {len(nahrady)}" + (f", nenalezeno nebo nejde ověřit {len(nezname)}" if nezname else ""))
    for p, (_, kolik) in zmenene.items():
        print(f"  {os.path.relpath(p, ROOT)}: {kolik}× {'opraveno' if opravit else 'k opravě'}")
    for o in nezname:
        print("  nenalezeno:", o)
    if opravit:
        for p, (nove, _) in zmenene.items():
            if os.path.islink(p):
                print(f"  přeskočeno (symbolický odkaz): {os.path.relpath(p, ROOT)}")
                continue
            tmp = f"{p}.{os.getpid()}.tmp"   # zápis do dočasného souboru a přejmenování: přerušení nezničí původní soubor
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(nove)
            presun(tmp, p)
        if zmenene:
            print("Hotovo. Web: cd web && npm run data && npm run build")
    elif nahrady:
        print(prikaz("Opravíš je: python3 -I tools/aron_img.py odkazy --opravit"))


if __name__ == "__main__":
    if sys.argv[1:2] in (["odkazy"], ["opravit-odkazy"]):   # opravit-odkazy [--zapsat] = název z originálu (#89)
        if sys.argv[2:] not in ([], ["--opravit"], ["--zapsat"]):
            sys.exit("Použití: aron_img.py odkazy [--opravit]")
        oprav_odkazy(bool(sys.argv[2:]))
        sys.exit(0)
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    if sys.argv[1] in ("info", "svazek", "link"):   # snadno zaměnitelné pořadí; „Svazek info není“ by mátlo
        sys.exit(f"Napřed apu_id, pak příkaz: aron_img.py {sys.argv[2]} {sys.argv[1]}" + "".join(" " + x for x in sys.argv[3:]))
    apu = cele_apu(sys.argv[1])
    try:
        vol = volume(apu)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            sys.exit(f"Svazek {apu} v ARONu není (HTTP 404) – zkontroluj apu_id (celé id z aron_search.py); "
                     "některé svazky z hledání ARON samotný nezveřejňuje, zkus jiný svazek fary.")
        chyba_archivu(e)
    except SIT + (ValueError,) as e:
        chyba_archivu(e)
    tiles = tiles_by_order(vol)
    if sys.argv[2] == "info":
        print(vol["name"], "|", vol.get("description"))
        print("scans:", len(tiles))
        sys.exit(0)
    if sys.argv[2] == "svazek":
        import zapis   # jen ta jedna položka, formát souboru zůstane (tools/zapis.py)
        fond, _, rest = vol["name"].partition(": ")
        polozka = dict(archiv=fond if rest else "", portal="ARON", svazek=rest or vol["name"],
                       popis=(vol.get("description") or "")[:300], snimku=len(tiles),
                       url=f"https://aron.vychodoceskearchivy.cz/apu/{vol['id']}")
        zapis.zapis("svazky", apu[:8], polozka, sloucit=True)   # dopsaná pole (obce…) zůstanou
        print(apu[:8], "->", polozka["svazek"])
        sys.exit(0)
    if sys.argv[2] == "link":
        n = int(sys.argv[3])
        # prohlížeč ARON najde snímek podle souboru TILE, jinak PUBLISHED, jinak THUMBNAIL; s id varianty PUBLISHED
        # by u svazku s dlaždicemi otevřel jiný snímek (#18)
        dao, soubor = najdi_snimek(vol, n)
        if soubor is None:
            bez_snimku(vol, tiles, n)
        print(f"https://aron.vychodoceskearchivy.cz/apu/{apu}/dao/{dao['id']}/file/{soubor['id']}")
        sys.exit(0)
    n = int(sys.argv[2])
    lo_zadano = len(sys.argv) > 3
    lo = int(sys.argv[3]) if lo_zadano else 0
    out = sys.argv[4] if len(sys.argv) > 4 else vychozi_vystup(apu, n)
    crop = tuple(float(v) for v in sys.argv[5].split(",")) if len(sys.argv) > 5 else None
    if n not in tiles:
        bez_snimku(vol, tiles, n)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    vysledek = None
    if sken(vol, n):
        try:
            vysledek = fetch_sken(sken(vol, n), lo, out, crop)
        except SIT:
            vysledek = None
        if not vysledek:
            print("Celý sken nejde stáhnout – zkouším dlaždice (pomalejší).", file=sys.stderr)
    lo_dlazdice = uroven_dlazdic(lo, lo_zadano, crop)
    if not vysledek and lo_dlazdice != lo:
        print("Dlaždice stahuji v polovičním rozlišení (plné by bylo asi 4× víc požadavků); "
              "plné rozlišení: zadej úroveň 0 výslovně, nebo jen výřez.", file=sys.stderr)
    try:
        path, dims = vysledek or fetch_image(tiles[n], lo_dlazdice, out, crop)
    except SIT + (ET.ParseError,) as e:
        chyba_archivu(e)
    print(path, f"uloženo {velikost(path)} (celý sken v plném rozlišení {dims[0]}×{dims[1]} px)")
    try:   # identita snímku do mapy knihy (tools/mapa.py): víme, že ho máme; popis obsahu doplní čtenář
        import mapa
        mapa.snimek_bezpecne("aron", apu[:8], n, "cache")
    except Exception:   # noqa: BLE001 – mapa nikdy nezastaví stahování
        pass
