import test from 'node:test';
import assert from 'node:assert/strict';
import { kronika, rozsah, udalostiOsoby } from './kronika.js';

const os = (slug: string, facts: string[], x = {}) => [slug, { slug, name: slug, facts, places: [{ name: 'Holice' }], ...x }];
const people = Object.fromEntries([
  os('jan', ['* 14. 2. 1790 Holice čp. 3', '× 3. 5. 1815 Holice, Eva', '† před 1860'], { spouse: 'eva', recRoles: { krest_jan_1790: 'křtěnec' } }),
  os('eva', ['* asi 1795', '× 3. 5. 1815 Holice, Jan', '† 1850 Holice'], { spouse: 'jan' }),
  os('petr', ['* 1816 Holice'], {}), os('skryty', ['* 1817'], { skryto: true }),
]);
const md = 'úvod [X](/osoba/petr/)\n## Začátek (1780–1815)\n[Jan](/osoba/jan/) a [Eva](/osoba/eva/)\n## Dál (1816–dnes)\n[Eva](/osoba/eva/), [Petr](/osoba/petr/), [S](/osoba/skryty/)\n## Bez roku\n[Jan](/osoba/jan/)\n';
const nadpisy = [{ text: 'Začátek (1780–1815)', slug: 'zacatek' }, { text: 'Dál (1816–dnes)', slug: 'dal' }, { text: 'Bez roku', slug: 'bez' }];

test('roky kapitoly z nadpisu', () => {
  assert.deepEqual(rozsah('Chalupa číslo 6 (1801–1850)'), [1801, 1850]);
  assert.deepEqual(rozsah('Milada a dál (1893–dnes)'), [1893, 9999]);
  assert.equal(rozsah('Dnes'), null);
});
test('události po kapitolách, sňatek jednou, skrytý nikde', () => {
  const k = kronika(md, nadpisy, people, { doby: [{ rok: 1805, text: 'Bitva' }, { rok: 1700, text: 'Dávno' }] });
  assert.deepEqual(k.map((x: any) => [x.id, x.udalosti.map((u: any) => u.doba ?? `${u.druh} ${u.lide.join('+')} ${u.datum}`)]), [
    ['zacatek', ['* jan 14. 2. 1790', '* eva asi 1795', 'Bitva', '× jan+eva 3. 5. 1815']], ['dal', ['* petr 1816', '† eva 1850']]]);
  assert.equal(k[0].udalosti[0].zapis, 'krest_jan_1790');
  assert.equal(k[0].udalosti[0].misto, 'Holice čp. 3');
});
test('přímý předek bere data z časové osy, otevřené datum se vynechá', () => {
  const r = { birth: { from: 1789.5, to: 1789.5, text: '1. 7. 1789' }, marriage: null, death: { from: null, to: 1860, text: 'před 1860' } };
  assert.deepEqual(udalostiOsoby(people.jan, r).map((u: any) => u.datum), ['1. 7. 1789']);
});
