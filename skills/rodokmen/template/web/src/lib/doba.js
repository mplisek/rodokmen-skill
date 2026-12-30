// Doba, ve které osoba žila, a linie po otci. Čisté funkce bez dat webu, test: doba.test.ts.

/** Roky života z textu „1791–1855“: { od, konec, presne }, nebo null, když chybí narození či úmrtí (tedy i u žijících). */
export function zivot(roky) {
  const m = String(roky ?? '').match(/^\D*(\d{4})\D+(\d{4})\D*$/);
  if (!m || Number(m[2]) < Number(m[1]) || Number(m[2]) - Number(m[1]) > 110 || /dolož|zmín|připom|žil/i.test(roky)) return null;
  return { od: Number(m[1]), konec: Number(m[2]), presne: /^\d{4}–\d{4}$/.test(roky.trim()) };
}

/** Události za života osoby podle roku, nejvýš `nejvys`: přednost mají místní (jen obce osoby) a důležité (vaha 2). Věk jen u přesných roků. */
export function zaZivota(roky, udalosti, obce = [], nejvys = 6) {
  const z = zivot(roky);
  if (!z) return [];
  const vaha = (u) => (u.obce ? 3 : u.vaha ?? 1);
  return udalosti.filter((u) => u.rok > z.od && u.rok <= z.konec && (!u.obce || u.obce.some((o) => obce.includes(o))))
    .sort((a, b) => vaha(b) - vaha(a) || a.rok - b.rok).slice(0, nejvys).sort((a, b) => a.rok - b.rok)
    .map((u) => ({ ...u, vek: z.presne ? u.rok - z.od : null }));
}

/** Linie po otci (otec, jeho otec…) od nejstaršího po osobu `od` včetně. */
export function poOtci(people, od) {
  const linie = [];
  for (let s = od; s && people[s] && !linie.includes(s); s = people[s].father) linie.unshift(s);
  return linie;
}
