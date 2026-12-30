// `npm run build`: sestaví web do dist/ (Astro + vyhledávání Pagefind).
// S více přístupy (data/web.json → pristupy) sestaví zvlášť verzi pro každý přístup do dist/_p/<přístup>/ –
// každá obsahuje jen větve svého přístupu; brána (Netlify / nginx) podle přihlášení pošle jen tu jeho.
//
// `npm run nahled` (= node scripts/build.mjs --nahled): data + jedna verze webu + náhled na http://localhost:4321.
// Jiný port: `npm run nahled -- --port 4322` (druhý náhled vedle už běžícího).
// Náhled verze pro jeden přístup: `npm run nahled -- --pristup <přístup>` (id přístupu vypíše npm run data).
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { npx as spustNpx, python } from "./python.mjs";
import { barvyPrihlaseni } from "./barvy_prihlaseni.mjs";
import { chybejiciStranky, zmizeleStranky } from "./uplnost.mjs";
import { zamkni } from "./zamek.mjs";

const web = fileURLToPath(new URL("../", import.meta.url));
// Windows drží čerstvě sestavenou složku (antivirus, náhled): mazání párkrát zopakovat místo pádu na EPERM
const SMAZAT = { recursive: true, force: true, maxRetries: 5, retryDelay: 200 };
const args = process.argv.slice(2);
const nahled = args.includes("--nahled");
const pristupArg = args.includes("--pristup") ? args[args.indexOf("--pristup") + 1] : null;
const port = args.includes("--port") ? args[args.indexOf("--port") + 1] : null;   // npm run nahled -- --port 4322

function npx(...a) {   // astro, pagefind z node_modules projektu
  const r = spustNpx(["--no-install", ...a], { cwd: web, stdio: "inherit" });
  if (r.status !== 0) process.exit(r.status ?? 1);
}
function exportuj(...a) {
  const r = python("export_web.py", a);
  if (r.status !== 0) process.exit(r.status ?? 1);
}
// stránky verze webu přístupu (pro poznámky napříč větvemi – netlify/poznamky.sablona.mjs, export_web.py je vloží)
function zapisStranky(id, dir) {
  const out = [];
  const projdi = (d, cesta) => {
    for (const e of readdirSync(d, { withFileTypes: true })) {
      if (e.isDirectory()) projdi(join(d, e.name), `${cesta}${e.name}/`);
      else if (e.name === "index.html") out.push(cesta);
    }
  };
  projdi(join(web, dir), "/");
  mkdirSync(join(web, "netlify", "stranky"), { recursive: true });
  writeFileSync(join(web, "netlify", "stranky", `${id}.json`), JSON.stringify(out.sort()));
}

function sestav(outDir) {
  npx("astro", "build", "--outDir", outDir);
  const prihlaseni = join(web, outDir, "prihlaseni.html");
  if (existsSync(prihlaseni)) writeFileSync(prihlaseni, barvyPrihlaseni(readFileSync(prihlaseni, "utf8"), readFileSync(join(web, "src", "styles", "global.css"), "utf8")));
  // jednotná značka rodu v textech všech stránek (ADR 0004); před pagefind, ať hledání zná hotový text
  const z = python("znackuj_rody.py", [join(web, outDir), "--site", join(web, "src", "data", "site.json")]);
  if (z.status !== 0) process.exit(z.status ?? 1);
  npx("pagefind", "--site", outDir);
  const chybi = chybejiciStranky(join(web, outDir), JSON.parse(readFileSync(join(web, "src", "data", "site.json"), "utf8")));
  if (chybi.length) neuplny(outDir, chybi);
}
function neuplny(slozka, chybi) {
  if (vicePristupu || pristupArg) exportuj();   // web/src nesmí zůstat s daty jednoho přístupu
  console.error(`\nCHYBA: neúplně sestavený web, v ${slozka} chybí ${chybi.length} stránek (např. ${chybi.slice(0, 3).join(", ")}).`
    + " Sestav ho znovu (npm run build); opakuje-li se to, je nejspíš soubor zamčený synchronizací (OneDrive) – pozastav ji nebo měj"
    + " projekt mimo synchronizovanou složku.");
  process.exit(1);
}

const cfgPath = join(web, "..", "data", "web.json");
const cfg = existsSync(cfgPath) ? JSON.parse(readFileSync(cfgPath, "utf8")) : {};
const vicePristupu = Array.isArray(cfg.pristupy) && cfg.pristupy.length > 0;

const odemkni = zamkni(nahled ? "npm run nahled" : "npm run build");
if (nahled) {
  if (pristupArg) exportuj("--pristup", pristupArg);
  else exportuj();
  rmSync(join(web, "dist"), SMAZAT);
  sestav("dist");
  const kontrola = spawnSync(process.execPath, [join(web, "scripts", "over_css.mjs")], { cwd: web, stdio: "inherit" });
  if (kontrola.status !== 0) process.exit(kontrola.status ?? 1);
  if (pristupArg) exportuj();   // zpět data celého rodokmenu (npm run dev)
  odemkni();   // běžící náhled už jen čte dist/, další sestavení smí začít
  // --ignore-lock: Astro 7 jinak pustí jen jeden náhled na projekt (druhý – třeba uživatelův vedle toho, který Claude nechal
  // běžet na pozadí – skončí chybou „Another astro preview server is already running“)
  npx("astro", "preview", "--ignore-lock", ...(port ? ["--port", port] : []));
} else if (!vicePristupu) {
  sestav("dist");
} else {
  const r = python("export_web.py", ["--seznam-pristupu"], { vystup: true });
  if (r.status !== 0) process.exit(r.status ?? 1);
  const ids = JSON.parse(r.stdout.trim().split("\n").pop());
  rmSync(join(web, "dist"), SMAZAT);
  rmSync(join(web, "netlify", "stranky"), SMAZAT);
  for (const id of ids) {
    console.log(`\n=== Přístup ${id} ===`);
    exportuj("--pristup", id, "--sdilene-obrazky");   // obrázky nejdou do verze přístupu, jsou jednou v dist/_o/
    sestav(join("dist", "_p", id));
    zapisStranky(id, join("dist", "_p", id));
  }
  for (const id of ids) {   // stránky mohly zmizet i později, během sestavování dalších verzí
    const slozka = join("dist", "_p", id);
    const chybi = zmizeleStranky(join(web, slozka), JSON.parse(readFileSync(join(web, "netlify", "stranky", `${id}.json`), "utf8")));
    if (chybi.length) neuplny(slozka, chybi);
  }
  exportuj("--obrazky-do", join(web, "dist", "_o"));   // obrázky všech přístupů jednou; brána pustí každému jen jeho
  cpSync(join(web, "dist", "_p", ids[0], "prihlaseni.html"), join(web, "dist", "prihlaseni.html"));
  exportuj();   // web/src zpět na data celého rodokmenu (npm run dev, náhled)
  console.log(`\nSestaveno ${ids.length} verzí webu (dist/_p/): ${ids.join(", ")}`);
}
