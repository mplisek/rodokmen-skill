// Dějiny domu: období slovy, události u hospodářů a lidé jednou (npm test). Vymyšlené osoby.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { kapitoly, lideDomu, mnozne, obdobi, rok } from './dum.js';

const h = (name: string, od: string, konec: string, slug?: string) => ({ name, od, do: konec, slug, st: 'doc' });
const u = (r: string) => ({ rok: r, text: r });
const rozpis = (drzitele: unknown[], ...roky: string[]) =>
  kapitoly({ drzitele, udalosti: roky.map(u) }).map((k: any) => [k.hospodar?.name ?? k.nadpis, k.udalosti.map((x: any) => x.rok).join(' ')]);

test('období slovy', () => {
  assert.deepEqual([['1786', '1822'], ['asi 1755', '1786'], ['1846–1853', '1880–1890'], ['před 1730', ''], ['1864', ''], ['asi 1864', ''], ['', 'před 1836'], ['', '1836'], ['', '']]
    .map(([a, b]) => obdobi(a, b)), ['1786–1822', 'asi 1755 až 1786', '1846–1853 až 1880–1890', 'před 1730', 'od roku 1864', 'asi od roku 1864', 'před 1836', 'do roku 1836', '']);
  assert.deepEqual([1, 3, 7].map((n) => mnozne(n, 'adresa', 'adresy', 'adres')), ['1 adresa', '3 adresy', '7 adres']);
  assert.deepEqual([rok('asi 1840'), rok('')], [1840, null]);
});

test('událost patří hospodáři, v jehož době začala; v roce převzetí novému', () => {
  assert.deepEqual(rozpis([h('A', '1786', '1822'), h('B', '1822', '1855')], '1654', '1786', '1810–1830', '1822', '1855', '1900'),
    [['Před prvním známým hospodářem', '1654'], ['A', '1786 1810–1830'], ['B', '1822 1855'], ['Po posledním známém hospodáři', '1900']]);
});

test('neznámý začátek se bere z konce předchozího, mezera má vlastní kapitolu', () => {
  assert.deepEqual(rozpis([h('A', 'před 1787', 'asi 1800'), h('B', '', 'před 1836'), h('C', '1864', '')], '1773', '1787', '1810', '1850', '1892'),
    [['Před prvním známým hospodářem', '1773'], ['A', '1787'], ['B', '1810'], ['Mezi známými hospodáři', '1850'], ['C', '1892']]);
  assert.deepEqual(rozpis([h('A', '', '1821'), h('B', 'po 1821', 'po 1910')], '1821', '1838', '1931'),
    [['Dříve', '1821'], ['A', ''], ['B', '1838 1931']]);
  assert.deepEqual(rozpis([h('A', '', '')], '1800', ''), [['Dříve', '1800'], ['A', ''], ['Neznámá doba', '']]);
});

test('bez hospodářů po stoletích', () => {
  assert.deepEqual(rozpis([], '1700', '1701', 'asi 1790', ''), [['17. století', '1700'], ['18. století', '1701 asi 1790'], ['Neznámá doba', '']]);
  assert.deepEqual(rozpis([]), []);
});

test('každý člověk domu jednou', () => {
  const lide = lideDomu({ drzitele: [h('Jan Novák', '1855', '1880', 'jan-novak-1824')],
    obyvatele: [{ name: 'Jan Novák', slug: 'jan-novak-1824', role: 'kovář', st: 'doc' }, { name: 'Jan Novák', role: 'tovaryš', st: 'doc' }] });
  assert.deepEqual(lide.map((x: any) => [x.klic, x.drzel, x.role]), [['jan-novak-1824', true, 'kovář'], ['Jan Novák', false, 'tovaryš']]);
});
