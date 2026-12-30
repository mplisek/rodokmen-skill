// Jen jedno sestavení nebo export v projektu najednou: `npm run build`, `nahled` a `data` přepisují stejná web/src/data a dist/.
// Souběh by nechal web neúplný a do verze pro jeden přístup by mohl dostat data celého rodokmenu.
// Zámek leží v dočasné složce systému (OneDrive ho nesynchronizuje) a po pádu nepřekáží: platí, jen dokud jeho proces běží.
import { createHash } from "node:crypto";
import { readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const WEB = fileURLToPath(new URL("../", import.meta.url));

export function cestaZamku(web = WEB) {
  const cesta = realpathSync.native(web);
  return join(tmpdir(), `rodokmen-web-${createHash("sha256").update(cesta).digest("hex").slice(0, 16)}.zamek`);
}

function bezi(pid) {
  try {
    process.kill(pid, 0);   // signál 0 nic neukončí, jen zjistí, že proces je
    return true;
  } catch (e) {
    return e.code === "EPERM";
  }
}

/** Kdo zámek drží ({pid, co, cas}), nebo null, když je volný či zbyl po ukončeném procesu. */
function drzitel(soubor) {
  try {
    const z = JSON.parse(readFileSync(soubor, "utf8"));
    return bezi(z.pid) ? z : null;
  } catch (e) {
    if (e.code === "ENOENT") return null;
    try {   // nedopsaný soubor: druhý proces ho právě zakládá, starší je zbytek po pádu
      return Date.now() - statSync(soubor).mtimeMs < 10_000 ? { pid: "?", co: "sestavení webu", cas: "právě teď" } : null;
    } catch {
      return null;
    }
  }
}

/** Zamkne projekt a vrátí funkci, která ho uvolní (jinak se uvolní s koncem procesu). Když už zamčený je, skončí s hláškou. */
export function zamkni(co, soubor = cestaZamku()) {
  for (let pokus = 0; pokus < 3; pokus++) {
    try {
      writeFileSync(soubor, JSON.stringify({ pid: process.pid, co, cas: new Date().toLocaleTimeString("cs") }), { flag: "wx" });
      const uvolni = () => {
        try {
          if (JSON.parse(readFileSync(soubor, "utf8")).pid === process.pid) rmSync(soubor, { force: true });
        } catch { /* už uvolněno */ }
      };
      process.on("exit", uvolni);
      return uvolni;
    } catch (e) {
      if (e.code !== "EEXIST") throw e;
      const z = drzitel(soubor);
      if (z) {
        console.error(`CHYBA: v tomhle projektu už běží ${z.co} (od ${z.cas}, proces ${z.pid}). Dvě najednou by si přepisovaly `
          + "data i hotový web – počkej, až skončí, a spusť to znovu.");
        process.exit(1);
      }
      rmSync(soubor, { force: true });
    }
  }
  console.error(`CHYBA: zámek sestavení ${soubor} nejde získat – spusť to znovu.`);
  process.exit(1);
}
