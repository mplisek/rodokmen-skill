#!/usr/bin/env python3
"""Bezpečný zápis souborů projektu (svazky.json, zvyrazneni.json, mista.json, data webu).

Soubor se zapíše celý naráz: nejdřív do dočasného souboru vedle, pak se vymění. Když nástroj spadne nebo ho někdo
přeruší uprostřed zápisu, zůstane původní soubor celý – nikdy ne useknutý napůl. Konce řádků vždy LF (i na Windows).
"""
import json, os, time


def opakuj(akce, *args, pokusu=10):
    """Zavolá akce(*args); PermissionError (Windows: soubor na okamžik drží OneDrive, antivirus nebo souběžný proces)
    zkusí znovu, celkem asi 4 s. Vydrží-li, výjimka projde ven."""
    for pokus in range(pokusu):
        try:
            return akce(*args)
        except PermissionError:
            if pokus == pokusu - 1:
                raise
            time.sleep(0.1 * (pokus + 1))


def presun(z, na):
    """os.replace, který počká na krátce zamčený soubor."""
    return opakuj(os.replace, z, na)


def pripis(path, text):
    """Připojí text na konec souboru (UTF-8, LF); na krátce zamčený soubor počká. Opakuje se jen otevření, ne zápis."""
    with opakuj(lambda: open(path, "a", encoding="utf-8", newline="\n")) as f:
        f.write(text)


def zapis_bajty(path, obsah):
    """Zapíše bajty atomicky."""
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "wb") as f:
            f.write(obsah)
        presun(tmp, path)
    finally:
        if os.path.exists(tmp):   # zápis selhal – dočasný soubor nenechávat
            try:
                os.remove(tmp)
            except OSError:   # nesmí zakrýt původní chybu
                pass


def zapis_text(path, text):
    """Zapíše text (UTF-8, LF) atomicky."""
    zapis_bajty(path, text.encode("utf-8"))


def obnov(zaloha):
    """Vrátí soubory do stavu {cesta: bajty, nebo None = neexistoval}; nezměněných se nedotkne. Jeden zamčený soubor
    nezastaví ostatní. Vrátí věty o souborech, které vrátit nešly (původní obsah je pak vedle v <soubor>.puvodni)."""
    potize = []
    for p, obsah in zaloha.items():
        try:
            if obsah is None:
                if os.path.exists(p):
                    opakuj(os.remove, p)
                continue
            if os.path.exists(p):
                with opakuj(open, p, "rb") as f:
                    if f.read() == obsah:
                        continue
            zapis_bajty(p, obsah)
        except OSError as e:
            veta = f"{p} se nepodařilo vrátit ({e})"
            if obsah is not None:
                try:
                    zapis_bajty(p + ".puvodni", obsah)
                    veta += f"; původní obsah je v {p}.puvodni"
                except OSError:
                    veta += "; původní obsah vezmi z historie gitu"
            potize.append(veta)
    return potize


def zapis_json(path, data, indent=1, konec=""):
    """JSON stejně jako dosud (ensure_ascii=False, odsazení 1), jen atomicky. `konec` = text za JSON (např. „\\n“)."""
    zapis_text(path, json.dumps(data, ensure_ascii=False, indent=indent) + konec)


if __name__ == "__main__":   # samokontrola: python3 -I tools/soubory.py
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "data", "x.json")
        zapis_json(p, {"a": "č"})
        assert open(p, encoding="utf-8").read() == '{\n "a": "č"\n}'
        try:
            zapis_json(p, {"b": object()})   # nejde převést na JSON – původní soubor musí zůstat
        except TypeError:
            pass
        assert open(p, encoding="utf-8").read() == '{\n "a": "č"\n}' and os.listdir(os.path.dirname(p)) == ["x.json"]
    print("soubory.py: samokontrola OK")
