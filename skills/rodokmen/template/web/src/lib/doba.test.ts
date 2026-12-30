// npm run test: události za života osoby a linie po otci
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { poOtci, zaZivota, zivot } from './doba.js';
import data from './udalosti.json' with { type: 'json' };

const U = [{ rok: 1800, text: 'a' }, { rok: 1810, vaha: 2, text: 'b' }, { rok: 1820, text: 'c', obce: ['Lhota'] }, { rok: 1850, text: 'd' }];
const text = (...a: [any, any, any?, any?]) => zaZivota(...a).map((u: any) => u.text).join('');

test('doba: jen události za života, místní jen lidem z obce', () => {
  assert.equal(text('1799–1830', U), 'ab');
  assert.equal(text('1799–1830', U, ['Lhota']), 'abc');
  assert.equal(text('1799–1850', U, ['Lhota'], 2), 'bc');   // přednost má místní a důležitá, řadí se podle roku
  assert.equal(text('1810–1830', U), '');                   // rok narození se nepočítá
});

test('doba: bez úmrtí nic, věk jen u přesných roků', () => {
  for (const r of ['* 1980', '', undefined, 'doložen 1724–1728', '1900–1850']) assert.equal(zivot(r), null, String(r));
  assert.equal(zaZivota('1799–1830', U)[0].vek, 1);
  assert.equal(zaZivota('asi 1799–1830', U)[0].vek, null);
});

test('doba: každá obecná událost má pramen', () => {
  const roky = data.udalosti.map((u) => u.rok);
  assert.deepEqual(roky, [...roky].sort((a, b) => a - b));
  for (const u of data.udalosti) assert.ok(u.text && u.zdroj.nazev && u.zdroj.url.startsWith('https://'), u.text);
});

test('linie po otci od nejstaršího, i při chybném kruhu', () => {
  assert.deepEqual(poOtci({ a: { father: 'b' }, b: { father: 'c' }, c: {} }, 'a'), ['c', 'b', 'a']);
  assert.deepEqual(poOtci({ a: { father: 'b' }, b: { father: 'a' } }, 'a'), ['b', 'a']);
});
