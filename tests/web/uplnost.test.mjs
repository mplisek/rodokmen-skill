// Úplnost sestavené verze webu (template/web/scripts/uplnost.mjs): chybějící stránka se pozná hned po sestavení verze.
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { after, test } from "node:test";
import { chybejiciStranky, zmizeleStranky } from "../../skills/rodokmen/template/web/scripts/uplnost.mjs";

const slozka = mkdtempSync(join(tmpdir(), "uplnost_"));
after(() => rmSync(slozka, { recursive: true, force: true }));
const site = { people: { "jan-novak": {} }, lines: { novakove: {} }, records: [{ key: "N1850" }] };
const STRANKY = ["index.html", "prihlaseni.html", "osoba/jan-novak/index.html", "rod/novakove/index.html", "zdroj/N1850/index.html"];

test("chybějící stránky vypíše, úplná verze projde", () => {
  assert.deepEqual(chybejiciStranky(slozka, site), STRANKY);
  for (const s of STRANKY) {
    mkdirSync(dirname(join(slozka, s)), { recursive: true });
    writeFileSync(join(slozka, s), "");
  }
  assert.deepEqual(chybejiciStranky(slozka, site), []);
  const soupis = ["/", "/osoba/jan-novak/", "/zdroj/N1850/"];
  assert.deepEqual(zmizeleStranky(slozka, soupis), []);
  rmSync(join(slozka, "osoba"), { recursive: true });
  assert.deepEqual(zmizeleStranky(slozka, soupis), ["/osoba/jan-novak/index.html"]);
  assert.deepEqual(chybejiciStranky(slozka, site), ["osoba/jan-novak/index.html"]);
  assert.deepEqual(chybejiciStranky(slozka, {}), []);
});
