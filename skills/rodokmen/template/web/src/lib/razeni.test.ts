import test from 'node:test';
import assert from 'node:assert/strict';
import { rokZTextu, podleRoku, obdobi, skupiny } from './razeni.js';
import { druhDokumentu, karty, nazevDokumentu } from './dokumenty.js';

test('rok z textu', () => {
  assert.equal(rokZTextu('asi 1850–1860'), 1850);
  assert.equal(rokZTextu('č. 12345, čp. 12'), 0);
  assert.equal(rokZTextu(undefined), 0);
});
test('podle roku: bez data na konec, shoda drží původní pořadí', () => {
  const x = [['a', 0], ['b', 1900], ['c', 1800], ['d', 1900]] as const;
  assert.deepEqual(podleRoku([...x], (y: any) => y[1]).map((y: any) => y[0]), ['c', 'b', 'd', 'a']);
});
test('období a skupiny', () => {
  assert.equal(obdobi(1800), '18|18. století');
  assert.equal(obdobi(1801), '19|19. století');
  const s = skupiny([{ klic: '99|Bez data', rok: 0 }, { klic: '19|19. století', rok: 1850 }, { klic: '19|19. století', rok: 1820 }]);
  assert.deepEqual(s.map((g: any) => [g.nadpis, g.clenove.map((c: any) => c.rok)]), [['19. století', [1820, 1850]], ['Bez data', [0]]]);
});
test('dokumenty: strany v jedné kartě, stará data bez nových polí', () => {
  const k = karty([{ img: 'c2', skupina: 'kr', strana: 2, datum: '1901' }, { img: 'f', caption: 'Svatba 1919' }, { img: 'c10', skupina: 'kr', strana: 10 }, { img: 'c1', skupina: 'kr', strana: 1, datum: '1901' }, { img: 'x', caption: 'Bez roku' }]);
  assert.deepEqual(k.map((x: any) => x.strany.map((d: any) => d.img)), [['c1', 'c2', 'c10'], ['f'], ['x']]);
  assert.equal(druhDokumentu({}).oddil, 'Ostatní');
  assert.equal(druhDokumentu({ druh: 'umrtni_list' }).nazev, 'úmrtní list');
  assert.equal(druhDokumentu({ druh: 'domaci_kniha' }).nazev, 'domaci kniha');
  assert.equal(nazevDokumentu({ caption: 'Popis' }), 'Popis');
});
