// Úplnost jedné sestavené verze webu: má úvodní a přihlašovací stránku a stránku každé osoby, rodu a zápisu ze svých dat (site.json).
// Soubory umí zmizet i po sestavení (souběžný běh, synchronizace OneDrive) – build.mjs proto kontroluje hned po každé verzi.
import { existsSync } from "node:fs";
import { join } from "node:path";

/** Cesty stránek, které ve složce verze chybí. */
export function chybejiciStranky(slozka, site) {
  const stranky = (cast, klice) => klice.map((k) => `${cast}/${k}/index.html`);
  return ["index.html", "prihlaseni.html", ...stranky("osoba", Object.keys(site.people ?? {})), ...stranky("rod", Object.keys(site.lines ?? {})),
    ...stranky("zdroj", (site.records ?? []).map((r) => r.key))].filter((s) => !existsSync(join(slozka, s)));
}

/** Stránky ze soupisu verze (adresy „/osoba/…/“ z netlify/stranky/<přístup>.json) a přihlášení, které už ve složce nejsou. */
export function zmizeleStranky(slozka, adresy) {
  return ["/prihlaseni.html", ...adresy.map((a) => `${a}index.html`)].filter((s) => !existsSync(join(slozka, s)));
}
