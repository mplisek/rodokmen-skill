// `npm run data`: spustí ../tools/export_web.py (data → web). Argumenty se předají dál (např. -- --nasazeni).
import { python } from "./python.mjs";
import { zamkni } from "./zamek.mjs";

// Astro 7 a lockfile potřebují Node ≥ 22.23.4 (reference/instalace.md) – říct to hned a srozumitelně, ne až chybou při `astro build`.
const [maj, min, patch] = process.versions.node.split(".").map(Number);
if (maj < 22 || (maj === 22 && (min < 23 || (min === 23 && patch < 4)))) {
  console.error(`CHYBA: web potřebuje Node 22.23.4 nebo novější, tady je ${process.versions.node}. Nainstaluj aktuální ` +
    "Node LTS (macOS: brew install node, Windows: winget install OpenJS.NodeJS.LTS, pak restart Claude Code) a spusť znovu.");
  process.exit(1);
}

zamkni("npm run data");
const run = python("export_web.py", process.argv.slice(2));
process.exit(run.status ?? 1);
