import test from 'node:test';
import assert from 'node:assert/strict';
import { kotvaOtazky, osobyPramene } from './hledame.js';

const people = [
  { slug: 'jan-1858', name: 'Jan Novák', years: '* 1858', facts: ['* 1858'] },
  { slug: 'jan-1890', name: 'Jan Novák', years: '1890–1954', facts: ['* 11. 12. 1890'], spouse: 'eva' },
  { slug: 'eva', name: 'Eva Malá', years: '', facts: [], spouse: 'jan-1890' },
  { slug: 'ota', name: 'Ota Dlouhý', years: '1700–1750', facts: [] },
];
test('kotva otázky je bez značek a diakritiky', () => {
  assert.equal(kotvaOtazky('<strong>Jan Novák (1890):</strong> křest?'), 'q-jan-novak-1890-krest');
  assert.ok(kotvaOtazky('ž'.repeat(200)).length <= 62);
});
test('osoba pramene jen při jednoznačné shodě', () => {
  assert.deepEqual(osobyPramene('<strong>Jan Novák (1890):</strong> křest', people), ['jan-1890']);
  assert.deepEqual(osobyPramene('<strong>Jan Novák a Eva Malá (1919):</strong> sňatek', people), ['jan-1890', 'eva']);
  assert.deepEqual(osobyPramene('<strong>Jan Novák (1801):</strong> křest', people), []);
  assert.deepEqual(osobyPramene('<strong>Ota Dlouhý (1890):</strong> křest', people), []);   // jediný toho jména, ale jiná doba
  assert.deepEqual(osobyPramene('<strong>Jan a Eva Novákovi (1919):</strong> úmrtí', people), []);
  assert.deepEqual(osobyPramene('bez osoby', people), []);
});
