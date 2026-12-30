// Seznam pro okamžité hledání podle názvu: osoby, rody, obce, domy a příběhy téhle verze webu (hledá v něm lib/hledani.js).
import site from '../data/site.json';
import domy from '../data/domy.json';
import { people, lines, lineByK, config, stories, href } from '../lib/data.js';

export function GET() {
  const pribehy = config.maVicePribehu ? stories.map((s) => ({ t: 'pribehy', n: s.title, u: `/pribehy/${s.slug}/`, p: s.lead || 'příběh', k: s.lead || '' }))
    : config.maPribeh ? [{ t: 'pribehy', n: config.pribeh?.menu || 'Příběh rodu', u: '/pribehy/', p: 'příběh' }] : [];
  const out = [
    ...Object.values(people).map((p) => ({ t: 'lide', n: p.name, u: href.person(p.slug), r: p.years || '', g: p.extra ? 50 : p.gen,
      p: [p.rel?.replace(/ \([^)]*\)$/, ''), p.line && lineByK[p.line] ? `rod ${lineByK[p.line].name}` : ''].filter(Boolean).join(' · '),
      k: [...(p.zap ?? []), ...(p.places ?? []).map((m) => m.name)].join(' ') })),
    ...Object.values(lines).map((l) => ({ t: 'rody', n: l.name, u: href.line(l.slug), p: l.desc || 'rod', g: 0 })),
    ...site.places.map((m) => ({ t: 'mista', n: m.name, u: href.place(m.slug), p: m.years ? `obec · ${m.years[0]}–${m.years[1]}` : 'obec', g: 0 })),
    ...domy.domy.map((d) => ({ t: 'mista', n: `${d.obec} čp. ${d.cp}`, u: `/domy/#${d.id}`, p: 'dům', g: 1 })),
    ...pribehy,
  ];
  return new Response(JSON.stringify(out), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
