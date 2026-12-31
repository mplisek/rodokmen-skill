// Dějiny domu (data/stavby.py → src/data/stavby.json): rozdělení událostí k hospodářům a lidé domu, každý jednou.
// Používá pages/domy/[id].astro. Roky v datech jsou text („asi 1840“, „před 1836“, „1846–1853“, prázdné = neznámé).

/** 1 adresa, 2 adresy, 5 adres */
export const mnozne = (n, jedna, dve, pet) => `${n} ${n === 1 ? jedna : n > 1 && n < 5 ? dve : pet}`;

/** První čtyřčíslí v textu, null = žádné. */
export const rok = (text) => Number(String(text ?? '').match(/\b(1[2-9]\d\d|20\d\d)\b/)?.[0]) || null;

/** Období slovy: „1786–1822“, „asi 1755 až 1786“, „od roku 1864“, „před 1730“ (ne „od před 1730“). */
export function obdobi(od, konec) {
  const okraj = (slovo, t) => (/^asi\s/.test(t) ? `asi ${slovo} roku ${t.slice(4)}` : /^\D/.test(t) ? t : `${slovo} roku ${t}`);
  if (od && konec) return /[\s–]/.test(od + konec) ? `${od} až ${konec}` : `${od}–${konec}`;
  return od ? okraj('od', od) : konec ? okraj('do', konec) : '';
}

/** Lidé domu: držitelé a obyvatelé dohromady, každý jednou (podle stránky osoby, bez ní podle jména). */
export function lideDomu(s) {
  const lide = new Map();
  for (const [druh, seznam] of [['drzi', s.drzitele], ['bydli', s.obyvatele]]) {
    for (const h of seznam) {
      const klic = h.slug || h.name;
      const c = lide.get(klic) ?? lide.set(klic, { klic, name: h.name, slug: h.slug, st: h.st, drzel: false, role: '', bydlel: null }).get(klic);
      if (druh === 'drzi') c.drzel = true;
      else { c.role = [c.role, h.role].filter(Boolean).join('; '); c.bydlel = h; }
    }
  }
  return [...lide.values()];
}

/** Kapitoly dějin: [{ hospodar | nadpis, udalosti }]. Událost patří hospodáři, v jehož době začala (podle prvního roku);
    v roce převzetí už novému. Neznámý začátek = konec předchozího. Co padne mimo známé hospodáře, má vlastní kapitolu.
    Bez hospodářů jsou kapitolami století. */
export function kapitoly(s) {
  if (!s.drzitele.length) {
    const stoleti = new Map();
    for (const u of s.udalosti) {
      const r = rok(u.rok), n = r ? `${Math.floor((r - 1) / 100) + 1}. století` : 'Neznámá doba';
      stoleti.set(n, [...(stoleti.get(n) ?? []), u]);
    }
    return [...stoleti].map(([nadpis, udalosti]) => ({ nadpis, udalosti }));
  }
  let predchozi = null;
  const doby = s.drzitele.map((h) => {
    const od = rok(h.od), konec = rok(h.do);
    const doba = { hospodar: h, od: od ? od + (/^po\s/.test(h.od) ? 1 : 0) : predchozi, do: /^po\s/.test(h.do ?? '') ? null : konec, udalosti: [], potom: [] };
    predchozi = konec ?? doba.od;
    return doba;
  });
  const pred = [], nezname = [];
  for (const u of s.udalosti) {
    const r = rok(u.rok);
    if (!r) { nezname.push(u); continue; }
    const d = doby.filter((x) => x.od && x.od <= r).reduce((a, b) => (a && a.od > b.od ? a : b), null);
    if (!d) pred.push(u);
    else if (d.do && r > d.do) d.potom.push(u);
    else d.udalosti.push(u);
  }
  const out = pred.length ? [{ nadpis: doby[0].od ? 'Před prvním známým hospodářem' : 'Dříve', udalosti: pred }] : [];
  doby.forEach((d, i) => {
    out.push({ hospodar: d.hospodar, udalosti: d.udalosti });
    if (d.potom.length) out.push({ nadpis: i === doby.length - 1 ? 'Po posledním známém hospodáři' : 'Mezi známými hospodáři', udalosti: d.potom });
  });
  if (nezname.length) out.push({ nadpis: 'Neznámá doba', udalosti: nezname });
  return out;
}
