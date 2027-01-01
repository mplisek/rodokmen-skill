// Kde se o osobě píše: příběhy, zajímavosti a otevřené otázky. Texty už prošly exportem, takže přístup najde jen to, co sám vidí.
import { getHeadings } from '../generated/zajimavosti.md';
import { config, issues, stories, zajimavostHref } from './data.js';
import { kotvaOtazky } from './hledame.js';
import { oddily, osobyVTextu } from './odkazy-osob.js';

const raw = import.meta.glob(['../generated/zajimavosti.md', '../generated/pribeh.md', '../generated/pribehy/*.md'], { query: '?raw', import: 'default', eager: true });
const kde = new Map();   // slug osoby → [{ title, href, druh }]
const pridej = (slug, z) => {
  const v = kde.get(slug) ?? [];
  if (!v.some((x) => x.href === z.href)) kde.set(slug, [...v, z]);
};

if (config.maVicePribehu) {
  for (const s of stories) for (const o of osobyVTextu(raw[`../generated/pribehy/${s.slug}.md`])) pridej(o, { title: s.title, href: `/pribehy/${s.slug}/`, druh: 'příběh' });
} else if (config.maPribeh) {
  const md = raw['../generated/pribeh.md'] ?? '';
  const title = md.match(/^title:\s*(.+?)\s*$/m)?.[1].replace(/^(['"])(.*)\1$/, '$2') ?? 'Příběh';
  for (const o of osobyVTextu(md)) pridej(o, { title, href: '/pribehy/', druh: 'příběh' });
}
const h2 = getHeadings().filter((h) => h.depth === 2);
oddily(raw['../generated/zajimavosti.md']).forEach((o, i) => {
  if (h2[i]) for (const s of osobyVTextu(o)) pridej(s, { title: h2[i].text, href: zajimavostHref(h2, { i }), druh: 'zajímavost' });
});
for (const i of issues) if (i.person && i.stav !== 'vyřešeno') pridej(i.person, { title: i.title, href: `/hledame/#${kotvaOtazky(i.title)}`, druh: 'otevřená otázka' });

export const zminkyOsoby = (slug) => kde.get(slug) ?? [];
