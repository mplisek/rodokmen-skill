// npm run test: okamžité hledání, odkazy do map a zmínky o osobách
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { hledej } from './hledani.js';
import { externiMapy, externiMapyHtml, vyletPoStopach } from './externi-mapa.js';
import { oddily, osobyVTextu } from './odkazy-osob.js';

const SEZNAM = [
  { n: 'Jan Novák', r: '1824–1890', k: 'Holice', g: 5 }, { n: 'Jan Novák', r: '1890–1944', k: 'Holice', g: 3 },
  { n: 'Marie Nováková', k: 'Nowakin Ostřetín', g: 4 }, { n: 'Holice', g: 0 }, { n: 'Holice čp. 12', g: 1 }, { n: 'Holice čp. 112', g: 1 },
];
const najdi = (q: string) => hledej(SEZNAM, q).map((x: any) => `${x.n}${x.r ? ' ' + x.r : ''}`);

test('hledání: bez diakritiky, všechna slova, bližší generace první', () => {
  assert.deepEqual(najdi('novak hol'), ['Jan Novák 1890–1944', 'Jan Novák 1824–1890']);
  assert.deepEqual(najdi('nováková'), ['Marie Nováková', 'Jan Novák 1890–1944', 'Jan Novák 1824–1890']);
  assert.deepEqual(najdi('nowakin'), ['Marie Nováková']);
  assert.deepEqual(najdi('1824'), ['Jan Novák 1824–1890']);
  assert.equal(najdi('holice')[0], 'Holice');
  assert.deepEqual(najdi('čp. 12'), ['Holice čp. 12']);
  assert.deepEqual(najdi('194'), ['Jan Novák 1890–1944']);
  const ohen = [{ n: 'Jan Vzorný', k: 'kovář', g: 1 }, { n: 'Kovář z Lhoty', k: 'o ohni', g: 9 }];
  assert.deepEqual(hledej(ohen, 'kovar').map((x: any) => x.n), ['Kovář z Lhoty', 'Jan Vzorný']);   // název má přednost před dalšími slovy
  assert.deepEqual([najdi('novák praha'), najdi('  ')], [[], []]);
});

test('odkazy do map: pořadí souřadnic', () => {
  const o = Object.fromEntries(externiMapy(50.1, 15.2));
  assert.match(o['Google Maps'], /query=50\.10000%2C15\.20000/);
  assert.match(o['Mapy.com'], /center=15\.20000,50\.10000/);
  assert.equal(new URL(o['Naplánovat cestu']).searchParams.get('destination'), '50.10000,15.20000');
  const html = externiMapyHtml('"><img>' as any, 14);
  assert.ok(!html.includes('<img'));
  assert.equal((html.match(/rel="noopener noreferrer"/g) ?? []).length, 3);
});

test('výlet po stopách: pořadí podle života, místa jednou, daleká vynechá', () => {
  const m = (t: string, name: string, lat: number, lon: number, text = '') => ({ t, name, lat, lon, text });
  const v = vyletPoStopach([m('death', 'C', 50.2, 15), m('home', 'B', 50.1, 15, 'kovář 1850'), m('birth', 'A', 50, 15), m('grave', 'C', 50.2, 15), m('home', 'Vídeň za mořem', 40, -74, '1860')])!;
  assert.deepEqual(v.mista.map((x: any) => x.name), ['A', 'B', 'C']);
  assert.deepEqual(v.vynechano.map((x: any) => x.name), ['Vídeň za mořem']);
  assert.equal(vyletPoStopach([m('birth', 'A', 50, 15), m('death', 'A', 50, 15)]), null);
  assert.equal(vyletPoStopach([m('birth', 'A', 50, 15), m('death', 'Z', 42, -71)]), null);
  const [g, a] = [new URL(v.odkazy[0][1]).searchParams, new URL(v.odkazy[1][1]).searchParams];
  assert.deepEqual([g.get('origin'), g.get('waypoints'), g.get('destination')], ['50.00000,15.00000', '50.10000,15.00000', '50.20000,15.00000']);
  assert.deepEqual([a.get('start'), a.get('waypoints'), a.get('end')], ['15.00000,50.00000', '15.00000,50.10000', '15.00000,50.20000']);
  // údaje s rokem podle roku; kolo do 80 km, pěšky do 25 km
  assert.deepEqual(vyletPoStopach([m('home', 'D', 50.3, 15, '1870 kovář'), m('home', 'B', 50.1, 15, '1860 učeň'), m('birth', 'A', 50, 15)])!.mista.map((x: any) => x.name), ['A', 'B', 'D']);
  const druhy = (lat: number) => vyletPoStopach([m('birth', 'A', 50, 15), m('death', 'B', lat, 15)])!.odkazy.map((x: any) => x[0]);
  assert.deepEqual([druhy(50.1), druhy(50.5), druhy(51)].map((x) => x.length), [4, 3, 2]);
});

test('zmínky: osoby v textu a oddíly', () => {
  const md = 'Úvod [x](/osoba/uvod/)\n## Jedna\n[Jan](/osoba/jan-novak-1850/) a [znovu](/osoba/jan-novak-1850) [zápis](/zdroj/abc/)\n## Dvě\n[Eva](/osoba/eva/)\n';
  assert.deepEqual(oddily(md).map(osobyVTextu), [['jan-novak-1850'], ['eva']]);
  assert.deepEqual(osobyVTextu(undefined), []);
});
