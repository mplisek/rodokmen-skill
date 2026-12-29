#!/usr/bin/env python3
"""Vlastní prohlížeč pro čtení portálů, kam skript nesmí (SOA Třeboň, eBadatelna, ZA Opava, MZA – viz ZAKAZ v tools/slusne.py)
a pro FamilySearch, kam bez přihlášení uživatele nic jiného nevidí (JEN_PROHLIZEC).

Čtení v prohlížeči tempem člověka je u těchto portálů povolené (reference/portaly.md, SKILL.md → Šetrně k archivům). Prohlížeč se nespouští ručně
(Start-Process, vlastní skript s Playwrightem), ale tímto nástrojem. Pravidla jsou zabudovaná v něm, ne v dobré vůli čtenáře:

  - Edge se spustí jako VLASTNÍ instance (vlastní --user-data-dir v pracovni/, --remote-debugging-port, bez adresy portálu), takže se
    nepřipojí k běžícímu prohlížeči uživatele (ten by volbu port ignoroval);
  - jen portály ze ZAKAZ a FamilySearch (ostatní čti nástroji přes brzdu, mezipaměť a mapu knihy), jeden archiv na relaci;
  - FamilySearch: uživatel se v tomto okně jednou přihlásí sám (přihlášení zůstane v profilu projektu); jen stránky, které
    čteš, po jedné – podmínky zakazují hromadné stahování a vytěžování;
  - mezi akcemi pauza aspoň 10 s (u MZA 15 s), nejvýš 120 otevření stránky za hodinu (žádné smyčky přes celé svazky);
  - HTTP 403/429/503, CAPTCHA nebo „příliš mnoho požadavků“ = stop: zapíše se do stavu brzdy (slusne.py) a nástroj další akce na ten archiv odmítne;
  - snímek obrazovky jen do pracovni/.

Použití (z kořene projektu):
  prohlizec.py stav                         Playwright, Edge, běžící relace (uživatel nic nespouští ani nenastavuje)
  prohlizec.py start [--port 9222]          spustí vlastní Edge (about:blank); jinak nic
  prohlizec.py otevri <url> [--cekani S]    přejde na adresu portálu (pauza, kontrola stopu); čeká nejvýš S sekund (10–60,
        výchozí 60). Neodpoví-li archiv dvakrát za sebou, zapíše se stop do brzdy.
  prohlizec.py klik <selektor> [--listovani]       klik na prvek stránky; otevře-li klik novou kartu, další příkazy míří na ni
  prohlizec.py klik <selektor> --stahni <pracovni/soubor.jpg>
        klik na tlačítko stažení portálu a uložení staženého souboru do pracovni/ (jeden klik = jeden soubor; nepřijde-li
        do 60 s, řekne to – neopakuj ve smyčce). Bez --stahni se stažený soubor po odpojení nástroje ztratí.
  prohlizec.py karty                        vypíše otevřené karty (* = aktuální)
  prohlizec.py karta <číslo>                přepne na jinou kartu
  prohlizec.py zavri <číslo>                zavře kartu (poslední zůstane)
  prohlizec.py pis <selektor> <text>               vyplní pole (např. hledání)
  prohlizec.py klavesa <Enter|Tab|Escape|šipky…>   stiskne klávesu v aktivním prvku stránky (potvrzení čísla snímku, hledání)
  prohlizec.py text [<selektor>]            vypíše text stránky nebo prvku (bez pauzy, jen čtení)
  prohlizec.py snimek <pracovni/soubor.png>        snímek obrazovky do pracovni/
  prohlizec.py stop                         ukončí vlastní Edge a relaci

Playwright: `python -m pip install --user playwright` (prohlížeč se nestahuje, použije se Edge). Nástroj běží bez -I, aby ho viděl i z
user-site. Návratové kódy: 0 v pořádku, 2 chyba použití nebo prostředí, 4 stop (archiv nás zpomaluje), 5 přihlášení nebo ověření člověkem.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import obraz  # noqa: E402
import slusne  # noqa: E402 – stav brzdy (stopky) a seznam portálů, kam skript nesmí; prohlížeč s ní sdílí stopky

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRACOVNI = os.path.join(ROOT, "pracovni")
STAV = os.path.join(PRACOVNI, ".prohlizec.json")
PROFIL = os.path.join(PRACOVNI, "prohlizec_profil")
PAUZA, MAX_OTEVRENI_ZA_HODINU = 10.0, 120
JEN_PROHLIZEC = ("familysearch.org",)   # skriptům vrací 403 a vyžaduje přihlášení uživatele; v ZAKAZ není (hlášky pro archivy)
PAUZA_ARCHIVU = {"mza.cz": 15.0}   # delší tempo archivu (reference/portaly.md); --listovani zůstává kvůli starším postupům
STOP_TEXT = re.compile(r"captcha|nejste robot|are you a robot|unusual traffic|too many requests|příliš mnoho požadavků|přístup byl zablokován|"
                       r"access denied|byl[ai]? jste zablokován", re.I)
KLAVESY = ("Enter", "Tab", "Escape", "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End")
CEKANI_PRVKU = 60000     # ms; portál po startu umí ukazovat prázdnou stránku i 45 s
CEKANI_STAZENI = 60000   # ms
MAX_BEZ_ODPOVEDI = 2     # tolikrát za sebou archiv neodpověděl = stop (jedno čekání trvá až minutu)
BEZ_ODPOVEDI = re.compile(r"timeout|ERR_(?:CONNECTION_(?!ABORTED)|TIMED_OUT|EMPTY_RESPONSE)", re.I)   # ne výpadek vlastní sítě
PRIPONY_STAZENI = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".jp2", ".pdf")
PRIHLASENI = re.compile(r"přihlaste se|přihlášení je vyžadováno|please log ?in|sign in to continue", re.I)


class Stop(Exception):
    """Další akce na archiv se odmítá (kód 4) nebo je potřeba člověk (kód 5)."""
    def __init__(self, zprava, kod=4):
        super().__init__(zprava)
        self.kod = kod


# ---------- čistá pravidla (testovatelná bez prohlížeče) ----------
def host_z_url(url):
    return (urlsplit(url).hostname or "").lower().rstrip(".")


def zakazany_portal(host):
    """Portál ze ZAKAZ (skript nesmí) nebo z JEN_PROHLIZEC – jen tam je prohlížeč určený. Vrací suffix, jinak None."""
    return next((s for s in (*slusne.ZAKAZ, *JEN_PROHLIZEC) if host == s or host.endswith("." + s)), None)


def pauza(minule, ted, host=""):
    """Kolik sekund ještě čekat od poslední akce (0 = hned)."""
    potreba = PAUZA_ARCHIVU.get(zakazany_portal(host), PAUZA)
    return max(0.0, potreba - (ted - minule)) if minule else 0.0


def moc_otevreni(otevreni, ted):
    return len([t for t in otevreni if t > ted - 3600]) >= MAX_OTEVRENI_ZA_HODINU


def duvod_stopu(status, text):
    """Důvod, proč archiv zastavit (HTTP 403/429/503, CAPTCHA, „příliš mnoho požadavků“), jinak None."""
    if status in (403, 429, 503):
        return f"HTTP {status}"
    if text and STOP_TEXT.search(text):
        return "stránka žádá ověření člověkem nebo hlásí zablokování"
    return None


def cesta_snimku(soubor, koren=None, pripony=(".png", ".jpg", ".jpeg")):
    """Absolutní cesta snímku obrazovky nebo staženého souboru; jen uvnitř pracovni/ projektu, jinak ValueError."""
    koren = os.path.abspath(koren or ROOT)
    p = os.path.abspath(os.path.join(koren, soubor))
    pracovni = os.path.join(koren, "pracovni") + os.sep
    if not p.startswith(pracovni) or not p.lower().endswith(pripony):
        raise ValueError(f"snímek obrazovky i stažený soubor jen do pracovni/ ({', '.join(pripony)})")
    return p


def cekani(page, spi):
    """Čekání, během kterého Playwright zpracuje události (nové karty) – samotný time.sleep je nezpracuje."""
    if spi is time.sleep and hasattr(page, "wait_for_timeout"):
        return lambda s: page.wait_for_timeout(s * 1000)
    return spi


def klik_se_stazenim(page, selektor, cil):
    """Klikne a stažený soubor uloží do `cil`. Playwright stažení z ovládaného prohlížeče přebírá k sobě a po odpojení maže,
    proto ho nástroj musí uložit sám, ještě připojený. Vrací True, False = do limitu se žádné stažení nespustilo."""
    kliknuto = False
    try:
        with page.expect_download(timeout=CEKANI_STAZENI) as stazeni:
            page.click(selektor, timeout=CEKANI_PRVKU)
            kliknuto = True
        os.makedirs(os.path.dirname(cil), exist_ok=True)
        stazeni.value.save_as(cil)
    except Exception as e:   # noqa: BLE001 – vypršení Playwrightu pozná jen podle názvu (modul nemusí být po ruce)
        if kliknuto and type(e).__name__ == "TimeoutError":
            return False
        raise
    return True


def stav_nacti(cesta=None):
    try:
        with open(cesta or STAV, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def stav_uloz(st, cesta=None):
    cesta = cesta or STAV
    os.makedirs(os.path.dirname(cesta), exist_ok=True)
    with open(cesta, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def web_zastaven(host):
    """Je web zastavený brzdou (po odmítnutí z nástrojů nebo z prohlížeče)? Vrací text, jinak None."""
    skupina, _ = slusne._skupina(host)
    if not skupina:
        return None
    st = slusne._nacti(slusne._cesta(skupina))
    return f"{skupina} je zastavený brzdou do {slusne._cas(st['stop'])} ({st.get('duvod', '')})" if st.get("stop", 0) > time.time() else None


def pred_akci(st, host, ted, listovani=False, otevreni=False):
    """Zkontroluje pravidla před akcí; vrací počet sekund, které je třeba počkat. Stop -> Stop."""
    if not zakazany_portal(host):
        raise Stop(f"{host} smí skript: čti ho nástroji přes brzdu, mezipaměť a mapu knihy (tools/), prohlížeč je jen pro portály ze ZAKAZ a FamilySearch", 2)
    if st.get("host") and st["host"] != host:
        raise Stop(f"relace je vázaná na archiv {st['host']} (jeden prohlížeč na jeden archiv): nejdřív `prohlizec.py stop`", 2)
    zast = web_zastaven(host)
    if zast:
        raise Stop(f"{zast}. Nezkoušej to znovu dřív, nic neobcházej, řekni uživateli, co se stalo.")
    if otevreni and moc_otevreni(st.get("otevreni", []), ted):
        raise Stop(f"{MAX_OTEVRENI_ZA_HODINU} otevření stránky za hodinu je strop: žádné smyčky přes celé svazky; počkej, nebo úkol vrať uživateli.")
    return pauza(st.get("posledni", 0), ted, host)


def po_akci(st, host, ted, otevreni=False):
    st["host"] = host
    st["posledni"] = ted
    if otevreni:
        st["otevreni"] = [t for t in st.get("otevreni", []) if t > ted - 3600] + [ted]
    return st


def vyhodnot_stranku(host, status, text):
    """Po načtení stránky: stop (zapíše se do brzdy) nebo přihlášení (kód 5); jinak nic."""
    duvod = duvod_stopu(status, text)
    if duvod:
        try:
            slusne.zastav(host, f"prohlížeč: {duvod}")
        except SystemExit:
            pass
        raise Stop(f"{host}: {duvod}. Archiv nás zpomaluje – další akce se na něj odmítají. Řekni uživateli, co se stalo; nic neobcházej.")
    if text and PRIHLASENI.search(text):
        raise Stop(f"{host}: stránka žádá přihlášení – vrať úkol uživateli.", 5)


def bez_odpovedi(st, host, chyba):
    """Archiv na otevření stránky neodpověděl: napodruhé za sebou stop v brzdě, stejně jako u nástrojů."""
    if not BEZ_ODPOVEDI.search(f"{type(chyba).__name__} {chyba}"):
        return
    st["bez_odpovedi"] = st.get("bez_odpovedi", 0) + 1
    if st["bez_odpovedi"] < MAX_BEZ_ODPOVEDI:
        raise Stop(f"{host} neodpověděl. Zkus to nejvýš ještě jednou za pár minut; po dalším takovém pokusu se archiv zastaví.", 2) from chyba
    st["bez_odpovedi"] = 0
    try:
        slusne.zastav(host, f"prohlížeč: {MAX_BEZ_ODPOVEDI}× za sebou bez odpovědi")
    except SystemExit:
        pass
    raise Stop(f"{host} {MAX_BEZ_ODPOVEDI}× za sebou neodpověděl, další akce se na něj odmítají (slusne.py stav). Řekni to uživateli.") from chyba


def zbyla_stara(st, page):
    """Text, když poslední otevření adresy selhalo a v kartě je pořád předchozí stránka (stažení by uložilo jiný snímek)."""
    n = st.get("neotevreno")
    if not n or getattr(page, "url", None) != n["zbyla"] or n["zbyla"] == n["url"]:
        return None
    return (f"stránka {n['url']} se neotevřela a v prohlížeči zůstala předchozí ({n['zbyla']}) – stažený snímek by byl jiný, "
            "než čekáš. Otevři adresu znovu (prohlizec.py otevri)")


def akce(co, args, page, st, host, ted, spi=time.sleep, karty=None):
    """Provede jednu akci nad stránkou (Playwright `page` nebo náhrada) podle pravidel; vrací výstup. `spi` = čekání (v testech
    náhrada), `karty` = funkce vracející otevřené karty (pro klik, který otevře novou)."""
    cti = co == "text"
    if not cti:
        cekej = pred_akci(st, host, ted, listovani=bool(args.get("listovani")), otevreni=(co == "otevri"))
        if cekej:
            spi(cekej)
            ted = time.time() if spi is time.sleep else ted + cekej
    out = ""
    status = None
    otevrena = False
    if co == "otevri":
        zbyla = getattr(page, "url", None)
        try:
            odpoved = page.goto(args["url"], wait_until="domcontentloaded", timeout=args.get("cekani") or 60000)
        except Exception as e:   # i nepovedené otevření je dotaz na archiv; v kartě mohl zůstat předchozí snímek
            po_akci(st, host, ted, otevreni=True)
            st["neotevreno"] = {"url": args["url"], "zbyla": zbyla}
            bez_odpovedi(st, host, e)
            raise
        st.pop("neotevreno", None)
        st.pop("bez_odpovedi", None)
        status = getattr(odpoved, "status", None)
    elif co == "klik":
        cil = cesta_snimku(args["stahni"], pripony=PRIPONY_STAZENI) if args.get("stahni") else None
        if cil and os.path.exists(cil):
            raise ValueError(f"{args['stahni']} už existuje – dej jiný název")
        if cil and (stara := zbyla_stara(st, page)):
            raise Stop(f"nestaženo: {stara}", 2)
        pred_karty = list(karty()) if karty else []
        if cil:
            if klik_se_stazenim(page, args["selektor"], cil):
                out = f"staženo: {args['stahni']}" + (f" ze stránky {page.url}" if getattr(page, "url", None) else "")
                if kopie := obraz.kopie_ke_cteni(cil):
                    out += (f"\nsnímek má vložený barevný profil skeneru, se kterým se zobrazuje s kostkami – prohlížej kopii "
                            f"{os.path.relpath(kopie, ROOT)}, výřez dělej z originálu")
            else:
                out = (f"STAŽENÍ SE NEPROVEDLO: do {CEKANI_STAZENI // 1000} s po kliknutí se žádné nespustilo – zkontroluj stránku "
                       "(prohlizec.py snimek) a klikni znovu jedním příkazem")
        else:
            page.click(args["selektor"], timeout=CEKANI_PRVKU)
        if not cil and karty:
            cekani(page, spi)(2)
            nove = [k for k in karty() if k not in pred_karty]
            if nove:
                nova = nove[-1]
                nova.wait_for_load_state("domcontentloaded", timeout=CEKANI_PRVKU)
                if zakazany_portal(host_z_url(nova.url)) == zakazany_portal(host):
                    page, otevrena = nova, True
                    out = f"otevřela se nová karta {nova.url} – další příkazy míří na ni (prohlizec.py karty)"
                else:
                    out = f"otevřela se nová karta mimo archiv ({nova.url}) – zůstávám na původní"
    elif co == "pis":
        page.fill(args["selektor"], args["text"], timeout=CEKANI_PRVKU)
    elif co == "klavesa":
        page.keyboard.press(args["klavesa"])
        cekani(page, spi)(2)   # stránka po potvrzení načítá další snímek
    elif co == "text":
        out = page.inner_text(args.get("selektor") or "body", timeout=30000)
    elif co == "snimek":
        page.screenshot(path=cesta_snimku(args["soubor"]), full_page=False)
        out = f"uloženo: {args['soubor']}"
    else:
        raise ValueError(f"neznámá akce {co}")
    if not cti:
        vyhodnot_stranku(host, status, page.inner_text("body", timeout=30000)[:4000] if co != "snimek" else "")
        po_akci(st, host, ted, otevreni=(co == "otevri" or otevrena))
        if getattr(page, "url", None):
            st["karta"] = page.url
    return out


# ---------- prostředí: Playwright, Edge, vlastní instance ----------
def playwright_je():
    """Vidí Playwright běžný Python (s user-site)? Nástroj běží bez -I; kontrola v podprocesu bez -I."""
    return subprocess.run([sys.executable, "-c", "import playwright"], capture_output=True).returncode == 0


def najdi_edge():
    kandidati = [os.environ.get("RODOKMEN_EDGE"), shutil.which("msedge"), shutil.which("microsoft-edge"),
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                 "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", shutil.which("google-chrome"), shutil.which("chromium")]
    return next((k for k in kandidati if k and os.path.isfile(k)), None)


def port_zije(port):
    import urllib.request   # jen 127.0.0.1: vlastní prohlížeč, ne web archivu
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2) as r:
            return r.status == 200
    except OSError:
        return False


def start(port=9222):
    st = stav_nacti()
    if st.get("port") and port_zije(st["port"]):
        return f"už běží (port {st['port']})"
    edge = najdi_edge()
    if not edge:
        raise Stop("Edge ani Chrome nenalezen (nastav RODOKMEN_EDGE na cestu k programu)", 2)
    os.makedirs(PROFIL, exist_ok=True)
    args = [edge, f"--remote-debugging-port={port}", f"--user-data-dir={PROFIL}", "--no-first-run", "--no-default-browser-check", "about:blank"]
    kw = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}   # oddělený proces
    p = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    for _ in range(40):
        if port_zije(port):
            stav_uloz({"pid": p.pid, "port": port, "profil": PROFIL, "start": time.strftime("%Y-%m-%d %H:%M:%S")})
            return f"vlastní Edge běží (port {port}, profil {os.path.relpath(PROFIL, ROOT)})"
        time.sleep(0.5)
    raise Stop(f"Edge se nepřipojil na port {port} do 20 s (zkus jiný --port)", 2)


def stop():
    st = stav_nacti()
    if not st.get("pid"):
        return "žádná vlastní relace"
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(st["pid"]), "/T", "/F"], capture_output=True)
        else:
            os.kill(int(st["pid"]), 15)
    except OSError:
        pass
    try:
        os.remove(STAV)
    except OSError:
        pass
    return "vlastní Edge ukončen"


def prehled():
    st = stav_nacti()
    zije = bool(st.get("port")) and port_zije(st["port"])
    return {"playwright": playwright_je(), "edge": najdi_edge(), "relace": zije, "port": st.get("port") if zije else None,
            "archiv": st.get("host") if zije else None,
            "napoveda": None if playwright_je() else "python -m pip install --user playwright (uživatel nic nespouští, nainstaluj to ty)"}


def prace_s_kartami(co, cislo, stranky, st):
    """Příkazy karty, karta a zavri nad seznamem otevřených karet (bez dotazu na archiv, proto bez pauzy)."""
    aktualni = next((i for i, p in enumerate(stranky) if p.url == st.get("karta")), 0)
    if co == "karty":
        return "\n".join(f"{'*' if i == aktualni else ' '} {i + 1}  {p.url}  {p.title()[:80]}" for i, p in enumerate(stranky))
    if not (cislo.isdigit() and 1 <= int(cislo) <= len(stranky)):
        raise ValueError(f"karta {cislo or '?'} není (prohlizec.py karty: 1–{len(stranky)})")
    i = int(cislo) - 1
    if co == "karta":
        host = host_z_url(stranky[i].url)
        if host and zakazany_portal(host) != zakazany_portal(st.get("host") or ""):
            raise ValueError(f"karta {cislo} nepatří archivu relace ({st.get('host')})")
        st["karta"] = stranky[i].url
        return f"aktuální karta {cislo}: {stranky[i].url}"
    if len(stranky) == 1:
        raise ValueError("poslední kartu nezavírám (relaci ukončí prohlizec.py stop)")
    adresa = stranky[i].url
    stranky[i].close()
    if i == aktualni:
        zbyle = [p for j, p in enumerate(stranky) if j != i]
        st["karta"] = zbyle[-1].url
    return f"zavřeno: {adresa}"


def pripoj(port, karta=None):
    from playwright.sync_api import sync_playwright
    pw = sync_playwright().start()
    br = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{port}")
    ctx = br.contexts[0] if br.contexts else br.new_context()
    if not ctx.pages:
        return pw, ctx.new_page()
    return pw, next((p for p in ctx.pages if p.url == karta), ctx.pages[0])


def main(argv=None):
    a = sys.argv[1:] if argv is None else list(argv)
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    co, rest = a[0], a[1:]
    listovani = "--listovani" in rest
    rest = [x for x in rest if x != "--listovani"]
    cekani_s = None
    if "--cekani" in rest:
        i = rest.index("--cekani")
        cekani_s, rest = "".join(rest[i + 1:i + 2]), rest[:i] + rest[i + 2:]
        if co != "otevri" or not cekani_s.isdigit() or not 10 <= int(cekani_s) <= 60:
            print("--cekani <10–60 s> patří jen k příkazu otevri", file=sys.stderr)
            return 2
    stahni = None
    if "--stahni" in rest:
        i = rest.index("--stahni")
        stahni, rest = (rest[i + 1] if i + 1 < len(rest) else ""), rest[:i] + rest[i + 2:]
    try:
        if co == "stav":
            print(json.dumps(prehled(), ensure_ascii=False, indent=1))
            return 0
        if co == "start":
            port = int(rest[rest.index("--port") + 1]) if "--port" in rest else 9222
            print(start(port))
            return 0
        if co == "stop":
            print(stop())
            return 0
        if co == "klavesa" and rest[:1] not in [[k] for k in KLAVESY]:
            print(f"klavesa: {', '.join(KLAVESY)}", file=sys.stderr)
            return 2
        if co not in ("otevri", "klik", "pis", "klavesa", "text", "snimek", "karty", "karta", "zavri"):
            print(f"neznámý příkaz {co}", file=sys.stderr)
            return 2
        st = stav_nacti()
        if not st.get("port") or not port_zije(st["port"]):
            print("vlastní prohlížeč neběží: prohlizec.py start", file=sys.stderr)
            return 2
        if not playwright_je():
            print("Playwright chybí: python -m pip install --user playwright", file=sys.stderr)
            return 2
        if stahni is not None and (co != "klik" or not stahni):
            raise ValueError("--stahni <pracovni/soubor> patří jen k příkazu klik")
        if co in ("karty", "karta", "zavri"):
            pw, page = pripoj(st["port"], st.get("karta"))
            try:
                print(prace_s_kartami(co, rest[0] if rest else "", list(page.context.pages), st))
            finally:
                stav_uloz(st)
                pw.stop()
            return 0
        args = {"listovani": listovani, "stahni": stahni, "cekani": int(cekani_s) * 1000 if cekani_s else None}
        if co == "otevri":
            args["url"], host = rest[0], host_z_url(rest[0])
        else:
            host = st.get("host") or ""
            if co == "klik":
                args["selektor"] = rest[0]
            elif co == "pis":
                args["selektor"], args["text"] = rest[0], rest[1]
            elif co == "klavesa":
                args["klavesa"] = rest[0]
            elif co == "text":
                args["selektor"] = rest[0] if rest else None
            elif co == "snimek":
                args["soubor"] = rest[0]
        if co != "otevri" and not host:
            print("relace ještě nemá archiv: nejdřív prohlizec.py otevri <url>", file=sys.stderr)
            return 2
        pw, page = pripoj(st["port"], st.get("karta"))
        try:
            out = akce(co, args, page, st, host if co != "text" else (host or ""), time.time(), karty=lambda: page.context.pages)
            print(out)
            if out.startswith("STAŽENÍ SE NEPROVEDLO"):
                return 2
        finally:
            stav_uloz(st)
            pw.stop()
        return 0
    except Stop as e:
        print(f"prohlizec: {e}", file=sys.stderr)
        return e.kod
    except (IndexError, ValueError) as e:
        print(f"chyba použití: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 – chyby Playwrightu (vypršený čas, net::ERR_ABORTED): jedna věta místo výpisu
        prvni = (str(e).strip().splitlines() or [type(e).__name__])[0][:300]
        rada = ("zkontroluj selektor a počkej, až se stránka načte" if "Timeout" in prvni else
                "otevři nejdřív úvodní stránku portálu a pak adresu snímku" if "ERR_ABORTED" in prvni else
                "zkontroluj relaci (prohlizec.py stav) a stránku (prohlizec.py snimek)")
        print(f"prohlizec: akce se nepovedla: {prvni} – {rada}; neopakuj ji ve smyčce.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
