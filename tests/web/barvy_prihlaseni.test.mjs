// Přihlašovací stránka přebírá barvy projektu (barvy_prihlaseni.mjs): node --test tests/web/barvy_prihlaseni.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { barvyPrihlaseni } from "../../skills/rodokmen/template/web/scripts/barvy_prihlaseni.mjs";

test("barvy ze stylů projektu, ostatní zůstane", () => {
  const html = "<style>:root { --bg: #fff; --jen-tady: 1px; }\n body { color: var(--bg); }</style>";
  assert.equal(barvyPrihlaseni(html, ":root {\n  --bg: #123456;\n  --jina: red;\n}\n:root { --bg: #000; }"), html.replace("#fff", "#123456"));
  assert.equal(barvyPrihlaseni(html, "body {}"), html);
  assert.equal(barvyPrihlaseni("bez stylu", ":root { --bg: red; }"), "bez stylu");
});
