// Zámek sestavení webu (template/web/scripts/zamek.mjs): dvě sestavení najednou se nepustí, zbytek po pádu nepřekáží.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { cestaZamku, zamkni } from "../../skills/rodokmen/template/web/scripts/zamek.mjs";

const slozka = mkdtempSync(join(tmpdir(), "zamek_"));
after(() => rmSync(slozka, { recursive: true, force: true }));
const modul = new URL("../../skills/rodokmen/template/web/scripts/zamek.mjs", import.meta.url).href;
const druhy = (soubor) => spawnSync(process.execPath, ["--input-type=module", "-e",
  `import { zamkni } from ${JSON.stringify(modul)}; zamkni("npm run data", ${JSON.stringify(soubor)}); console.log("pusteno");`], { encoding: "utf8" });

test("druhé sestavení skončí s hláškou, po uvolnění projde a zámek po sobě uklidí", () => {
  const soubor = join(slozka, "a.zamek");
  const odemkni = zamkni("npm run build", soubor);
  const r = druhy(soubor);
  assert.equal(r.status, 1);
  assert.match(r.stderr, new RegExp(`už běží npm run build .*proces ${process.pid}`));
  assert.ok(existsSync(soubor), "cizí zámek druhý proces nesmaže");
  odemkni();
  assert.match(druhy(soubor).stdout, /pusteno/);
  assert.ok(!existsSync(soubor));
});

test("zámek po ukončeném procesu a poškozený starý zámek nepřekáží", () => {
  const soubor = join(slozka, "b.zamek");
  const mrtvy = spawnSync(process.execPath, ["-e", ""]).pid;
  writeFileSync(soubor, JSON.stringify({ pid: mrtvy, co: "npm run build", cas: "1:00" }));
  assert.equal(druhy(soubor).status, 0);
  writeFileSync(soubor, "");
  assert.equal(druhy(soubor).status, 1, "právě zakládaný zámek platí");
  writeFileSync(soubor, "");
  utimesSync(soubor, new Date(Date.now() - 60_000), new Date(Date.now() - 60_000));
  assert.equal(druhy(soubor).status, 0);
});

test("každý projekt má svůj zámek", () => {
  assert.notEqual(cestaZamku(slozka), cestaZamku());
});

test("sestavení i export zámek berou", () => {
  for (const f of ["build.mjs", "data.mjs"]) {
    assert.match(readFileSync(new URL(`../../skills/rodokmen/template/web/scripts/${f}`, import.meta.url), "utf8"), /zamkni\(/);
  }
});
