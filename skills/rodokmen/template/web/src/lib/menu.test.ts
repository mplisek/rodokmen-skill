// npm run test: skupiny menu, skrývání stránek bez dat a zvýraznění podřízených stránek
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { polozkyMenu } from './menu.js';
import { IKONY } from './ikony.js';

const vse = Object.fromEntries(['novinky', 'pribeh', 'zajimavosti', 'statistiky', 'osobnosti', 'rody', 'mapa', 'vejir', 'osa', 'predci', 'jmena',
  'prijmeni', 'zapisy', 'dokumenty', 'hledame', 'najit', 'poznamky'].map((k) => [k, true]));
const menu = (path: string, stranky: any = vse, domy = true) => polozkyMenu({ stranky, domy, path });
const aktivni = (path: string) => menu(path).filter((s) => s.aktivni).map((s) => s.nazev);

test('menu: všechny stránky jsou v něm právě jednou', () => {
  const url = menu('/').flatMap((s) => s.polozky.map((p) => p.url));
  assert.equal(url.length, 18);
  assert.equal(new Set(url).size, 18);
});

test('menu: každá skupina i položka má ikonu', () => {
  for (const s of menu('/')) for (const x of [s, ...s.polozky]) assert.ok((IKONY as any)[x.ikona], x.nazev);
});

test('menu: stránka bez dat a prázdná skupina v něm nejsou', () => {
  const m = menu('/', { ...vse, zapisy: false, osobnosti: false, jmena: false, prijmeni: false });
  assert.ok(!m.some((s) => s.nazev === 'Lidé'));
  assert.ok(!m.flatMap((s) => s.polozky).some((p) => p.url === '/zapisy/'));
  assert.ok(!menu('/', vse, false).flatMap((s) => s.polozky).some((p) => p.url === '/domy/'));
  assert.deepEqual(menu('/', {}, false), []);
});

test('menu: podřízená stránka zvýrazní svou skupinu', () => {
  assert.deepEqual(aktivni('/'), []);
  for (const a of ['/osoba/x/', '/rodina/x/', '/rod/x/', '/rody/', '/vejir/x/']) assert.deepEqual(aktivni(a), ['Rodokmen'], a);
  for (const a of ['/misto/x/', '/domy/x/']) assert.deepEqual(aktivni(a), ['Místa'], a);
  assert.deepEqual(aktivni('/zdroj/x/'), ['Prameny']);
  const [rody] = menu('/rod/x/')[0].polozky.filter((p) => p.url === '/rody/');
  assert.equal(rody.current, 'true');
  assert.equal(menu('/rody/')[0].polozky.find((p) => p.url === '/rody/')!.current, 'page');
});
