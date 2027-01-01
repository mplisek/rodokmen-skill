// Stránka „Co hledáme“: kotvy otázek a osoby, o kterých se v pramenu píše. Čisté funkce bez dat webu, test: hledame.test.ts.
import { bezDiakritiky } from './hledani.js';

/** Kotva otázky z jejího textu (bez HTML), stejná na stránce „Co hledáme“ i v odkazu ze stránky osoby. */
export const kotvaOtazky = (text) => 'q-' + bezDiakritiky(String(text ?? '').replace(/<[^>]+>/g, '')).replace(/[^a-z0-9]+/g, '-').slice(0, 60).replace(/^-+|-+$/g, '');

const roky = (t) => (String(t ?? '').match(/\b(1[4-9]\d\d|20\d\d)\b/g) ?? []).map(Number);

/**
 * Osoby z tučného začátku pramene: „Jan Novák (1890)“, „Petr Novák a Eva Malá (1889)“ → slugy. Jen při jednoznačné shodě jména a roku
 * (narození nebo událost v údajích osoby, u dvojice i manželé); jinak nic – raději bez odkazu než na jiného člověka.
 */
export function osobyPramene(html, people) {
  const popis = String(html).match(/^\s*<strong>([^<]+?):?<\/strong>/)?.[1];
  const rok = roky(popis?.match(/\(([^)]*)\)/)?.[1]);
  if (!popis || !rok.length) return [];
  const sedi = (p) => rok.some((r) => roky(p.years).includes(r) || (p.facts ?? []).some((f) => /^[*×†]/.test(f) && roky(f).includes(r)));
  const jmena = popis.replace(/\([^)]*\).*$/, '').split(/\s+a\s+/).map((j) => j.trim());
  const shody = jmena.map((j) => people.filter((p) => p.name === j));
  const jiste = shody.map((s) => { const v = s.length > 1 ? s.filter(sedi) : s; return v.length === 1 ? v[0] : null; });
  if (jmena.length === 1) return jiste[0] && sedi(jiste[0]) ? [jiste[0].slug] : [];
  if (jmena.length !== 2) return [];
  const par = shody[0].flatMap((a) => shody[1].filter((b) => a.spouse === b.slug || b.spouse === a.slug).map((b) => [a.slug, b.slug]));
  return par.length === 1 ? par[0] : [];
}
