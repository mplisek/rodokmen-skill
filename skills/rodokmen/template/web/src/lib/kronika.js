// Kronika příběhu: události lidí, o kterých se v kapitolách píše, seřazené podle času. Čisté funkce bez dat webu, test: kronika.test.ts.
import { oddily, osobyVTextu } from './odkazy-osob.js';

const ROLE = { '*': /křtěn|narozen|dítě/i, '×': /ženich|nevěsta|snoubenec/i, '†': /zemřel/i };
const DRUH = { birth: '*', marriage: '×', death: '†' };
const DATUM = /^\s*(?:\(?(?:[1-4]|I{1,3}|IV)\.\)?\s+(?=\d))?((?:asi\s+)?(?:\d{1,2}\.\s*\d{1,2}\.\s*|\d{1,2}\/)?(1[4-9]\d\d|20\d\d)(?!\d))/;

/** Roky kapitoly z nadpisu: „Chalupa (1801–1850)“, „Dnes (1957–dnes)“, „(1651)“; bez roku null. */
export function rozsah(nadpis) {
  const r = (String(nadpis).match(/\b(1[4-9]\d\d|20\d\d)\b/g) ?? []).map(Number);
  return r.length ? [Math.min(...r), /dnes/i.test(nadpis) ? 9999 : Math.max(...r)] : null;
}

const razeni = (datum, rok) => {
  const m = datum.match(/(\d{1,2})\.\s*(\d{1,2})\.\s*\d{4}/) ?? datum.match(/()(\d{1,2})\/\d{4}/);
  return rok * 10000 + (m ? Number(m[2]) * 100 + Number(m[1] || 0) : 0);
};

/** Narození, sňatek a úmrtí osoby s rokem: [{ druh, datum, rok, misto }]. Přímí předci z časové osy, ostatní z údajů; „před“ a „po“ se vynechá. */
export function udalostiOsoby(p, radek) {
  const mista = (p.places ?? []).map((m) => m.name ?? m);
  const misto = (druh, rok) => {
    const f = p.facts.find((x) => x.startsWith(druh) && x.includes(String(rok)));
    const zbytek = f?.slice(f.indexOf(String(rok)) + 4).match(/^\s+([^,(–;]+)/)?.[1].trim();
    return zbytek && mista.some((m) => zbytek.startsWith(m)) ? zbytek : '';
  };
  const nalez = radek
    ? Object.entries(DRUH).filter(([k]) => radek[k]?.from != null && radek[k].to != null).map(([k, druh]) => ({ druh, datum: radek[k].text, rok: Number(radek[k].text.match(/\d{4}/)?.[0]) }))
    : p.facts.flatMap((f) => { const m = '*×†'.includes(f[0]) && f.slice(1).match(DATUM); return m ? [{ druh: f[0], datum: m[1], rok: Number(m[2]) }] : []; });
  return nalez.filter((u) => u.rok).map((u) => ({ ...u, misto: misto(u.druh, u.rok) }));
}

/**
 * Kapitoly příběhu s událostmi: [{ nadpis, id, udalosti: [{ druh, datum, rok, misto, lide, zapis } | { doba, rok }] }]; kapitola bez událostí vypadne.
 * Událost patří do první kapitoly, která o člověku píše a do jejíchž let spadá. Sňatek dvojice je jednou.
 */
export function kronika(md, nadpisy, people, { radky = [], doby = [] } = {}) {
  const osa = new Map();
  for (const r of radky) if (!osa.has(r.slug)) osa.set(r.slug, r);
  const hotovo = new Map();
  const kapitoly = oddily(md).map((text, i) => {
    const nadpis = nadpisy[i]?.text ?? text.split('\n')[0].trim(), roky = rozsah(nadpis), udalosti = [];
    for (const slug of osobyVTextu(text)) {
      const p = people[slug];
      if (!p || p.skryto || !roky) continue;
      for (const u of udalostiOsoby(p, osa.get(slug))) {
        if (u.rok < roky[0] || u.rok > roky[1]) continue;
        const druzi = u.druh === '×' ? [p.spouse, ...(p.partners ?? []).map((x) => x.slug)].filter((s) => s && people[s]) : [];
        const stejna = hotovo.get(`${u.druh}${slug}${u.rok}`) ?? druzi.map((s) => hotovo.get(`×${s}${u.rok}`)).find(Boolean);
        if (stejna) { if (!stejna.lide.includes(slug)) stejna.lide.push(slug); stejna.misto ||= u.misto; continue; }
        const zapis = Object.entries(p.recRoles ?? {}).find(([k, role]) => ROLE[u.druh].test(role) && k.includes(String(u.rok)))?.[0];
        const z = { ...u, lide: [slug], zapis };
        if (u.druh === '×' && p.spouse && people[p.spouse] && !people[p.spouse].skryto && osa.get(slug)) z.lide.push(p.spouse);
        udalosti.push(z);
        hotovo.set(`${u.druh}${slug}${u.rok}`, z);
      }
    }
    return { nadpis, id: nadpisy[i]?.slug, roky, udalosti };
  }).filter((k) => k.udalosti.length);
  for (const d of doby) {
    const k = kapitoly.find((x) => d.rok >= x.roky[0] && d.rok <= x.roky[1]);
    k?.udalosti.push({ doba: d.text, rok: d.rok });
  }
  for (const k of kapitoly) k.udalosti.sort((a, b) => (a.doba ? a.rok * 10000 : razeni(a.datum, a.rok)) - (b.doba ? b.rok * 10000 : razeni(b.datum, b.rok)));
  return kapitoly;
}
