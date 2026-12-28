"""Společné pomocné funkce pro práci s obrázky (hledání ImageMagicku).

Ostatní nástroje ho importují takto (`python3 -I` nepřidává složku skriptu do cesty, proto ji přidáme sami):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from obraz import magick
"""
import glob, os, shutil, struct, subprocess, sys, tempfile


def najdi_magick():
    """Cesta k ImageMagicku, nebo None. ImageMagick 7 (magick), jinak 6 (convert) – ten ale ne na Windows, kde je convert.exe jiný program."""
    return (shutil.which("magick") or next(iter(sorted(glob.glob(r"C:\Program Files\ImageMagick*\magick.exe"))), None)
            or (os.name != "nt" and shutil.which("convert")) or None)


def magick():
    """Cesta k ImageMagicku; když chybí, skončí hned (před stahováním) srozumitelnou hláškou."""
    m = najdi_magick()
    if not m:
        sys.exit("Chybí ImageMagick (příkaz magick). Nainstaluj ho (macOS: brew install imagemagick, "
                 "Windows: winget install ImageMagick.ImageMagick a restart Claude Code) a spusť nástroj znovu.")
    return m


def srgb_icc():
    """Obsah barevného profilu sRGB (ICC v2) – sestavený tady, protože systémový soubor na každém počítači není."""
    fix = lambda *c: b"".join(struct.pack(">i", round(x * 65536)) for x in c)
    xyz = lambda *c: b"XYZ \0\0\0\0" + fix(*c)
    lin = [i / 1023 for i in range(1024)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in lin]
    krivka = b"curv\0\0\0\0" + struct.pack(">I", len(lin)) + b"".join(struct.pack(">H", round(x * 65535)) for x in lin)
    popis = b"desc\0\0\0\0" + struct.pack(">I", 5) + b"sRGB\0" + b"\0" * (4 + 4 + 2 + 1 + 67)
    znacky = [(b"desc", popis), (b"cprt", b"text\0\0\0\0CC0\0"), (b"wtpt", xyz(0.9642, 1.0, 0.8249)),
              (b"rXYZ", xyz(0.4361, 0.2225, 0.0139)), (b"gXYZ", xyz(0.3851, 0.7169, 0.0971)),
              (b"bXYZ", xyz(0.1431, 0.0606, 0.7142)), (b"rTRC", krivka), (b"gTRC", krivka), (b"bTRC", krivka)]
    tabulka, data, kde = struct.pack(">I", len(znacky)), b"", {}
    zacatek = 128 + 4 + 12 * len(znacky)
    for jmeno, obsah in znacky:
        if obsah not in kde:   # tři stejné křivky leží v profilu jednou
            kde[obsah] = zacatek + len(data)
            data += obsah + b"\0" * (-len(obsah) % 4)
        tabulka += jmeno + struct.pack(">II", kde[obsah], len(obsah))
    hlava = bytearray(128)
    hlava[0:4] = struct.pack(">I", zacatek + len(data))
    hlava[8:24] = struct.pack(">I", 0x02100000) + b"mntrRGB XYZ "
    hlava[24:36] = struct.pack(">6H", 2026, 1, 1, 0, 0, 0)
    hlava[36:40] = b"acsp"
    hlava[68:80] = fix(0.9642, 1.0, 0.8249)
    return bytes(hlava) + tabulka + data


def na_srgb(m, src):
    """Parametry pro ImageMagick, které barevný snímek s vlastním profilem (skenery archivů, eBadatelna) převedou do sRGB;
    bez toho vychází po zmenšení a převodu vybledlý do žluta se zelenavým inkoustem. Jinak prázdný seznam.
    Parametry patří hned za vstupní soubor."""
    r = subprocess.run([m, "-quiet", src + "[0]", "-format", "%[colorspace]|%[profiles]", "info:"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    prostor, _, profily = r.stdout.partition("|")
    if r.returncode or "Gray" in prostor or not {"icc", "icm"} & set(profily.strip().lower().split(",")):
        return []
    cil = os.path.join(tempfile.gettempdir(), "rodokmen_srgb.icc")
    obsah = srgb_icc()
    if not (os.path.exists(cil) and open(cil, "rb").read() == obsah):
        tmp = f"{cil}.{os.getpid()}.tmp"
        with open(tmp, "wb") as f:
            f.write(obsah)
        os.replace(tmp, cil)
    return ["-profile", cil]


def profil_skeneru(cesta):
    """Má JPEG vložený velký barevný profil (ICC ve více blocích, skenery Omniscan)? Obraz je v pořádku, ale prohlížeče obrázků
    s takovým profilem ukážou hrubé kostky a falešné barvy."""
    with open(cesta, "rb") as f:
        if f.read(2) != b"\xff\xd8":
            return False
        while (h := f.read(4)) and len(h) == 4 and h[0] == 0xFF and h[1] != 0xDA:
            delka = int.from_bytes(h[2:4], "big") - 2
            zacatek = f.read(min(delka, 14)) if delka > 0 else b""
            if h[1] == 0xE2 and zacatek.startswith(b"ICC_PROFILE\0") and len(zacatek) == 14 and zacatek[13] > 1:
                return True
            f.seek(max(0, delka - len(zacatek)), 1)
    return False


def kopie_ke_cteni(cesta):
    """Ke snímku s profilem skeneru uloží vedle <název>_cteni.jpg v běžných barvách sRGB; originál nezmění.
    Vrátí cestu kopie, None = není potřeba nebo se nepovedla."""
    m = najdi_magick()
    if not m or not profil_skeneru(cesta):
        return None
    out = os.path.splitext(cesta)[0] + "_cteni.jpg"
    r = subprocess.run([m, cesta + "[0]", *na_srgb(m, cesta), "-quality", "92", out], capture_output=True)
    return out if r.returncode == 0 and os.path.exists(out) else None


if __name__ == "__main__":   # obraz.py ke-cteni <snimek.jpg> …
    if sys.argv[1:2] != ["ke-cteni"] or len(sys.argv) < 3:
        sys.exit("Použití: obraz.py ke-cteni <snimek.jpg> …  (kopie <název>_cteni.jpg, když snímek kazí barevný profil skeneru)")
    for s in sys.argv[2:]:
        print(kopie_ke_cteni(s) or f"{s}: kopie není potřeba" if najdi_magick() else "chybí ImageMagick")
