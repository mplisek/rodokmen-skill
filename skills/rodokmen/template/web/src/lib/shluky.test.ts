// Spojování blízkých značek na mapě (npm test).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { shluky } from './shluky.js';

const b = (x: number, vaha = 1) => ({ x, y: 0, vaha });
const v = () => 24;
const pocty = (s: any[]) => s.map((x) => x.length).sort();

test('blízké se spojí, vzdálené zůstanou; místo má podle nejtěžšího', () => {
  const s = shluky([b(0), b(10, 5), b(100)], v);
  assert.deepEqual(pocty(s), [1, 2]);
  assert.deepEqual(s.find((x) => x.length === 2)!.map((x: any) => x.x), [10, 0]);
  assert.deepEqual(pocty(shluky([b(0, 9), b(20), b(40), b(60)], v)), [2, 2]);   // neřetězí se
  assert.deepEqual(shluky([], v), []);
});

test('žádné dvě výsledné značky se nepřekrývají a nic se neztratí', () => {
  const body = Array.from({ length: 200 }, (_, i) => ({ x: (i * 37) % 300, y: (i * 91) % 200, vaha: 1 + (i % 9) }));
  const vel = (n: number) => Math.max(24, 14 + Math.sqrt(n) * 4.4), s = shluky(body, vel);
  assert.equal(s.reduce((a, x) => a + x.length, 0), 200);
  s.forEach(([p], i) => s.slice(i + 1).forEach(([q]) => assert.ok(Math.max(Math.abs(p.x - q.x), Math.abs(p.y - q.y)) >= (vel(p.vaha) + vel(q.vaha)) / 2)));
});
