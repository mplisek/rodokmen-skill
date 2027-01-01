// Data exported from the research repo by tools/export_web.py (re-run `npm run data` after changes).
import site from '../data/site.json';
import stories from '../generated/pribehy.json';
import dejiny from '../data/stavby.json';

export const { people, families, lines, stats, issues, hypotheses, docs, config, timeline } = site;
export { stories };
/** Osoby mimo přímou linii (data/osoby.py RODINA). Šablona je nepoužívá; zůstává pro stránku strom.astro, kterou si projekt
    ze starší verze mohl nechat (aktualizace nic nemaže) – bez exportu by se web nesestavil. */
export const others = site.others ?? [];
// přístup (export_web.py): id, název, výchozí osoby, práva; stránky s daty (menu ukáže jen je)
export const pristup = site.pristup ?? { id: 'vse', koreny: [site.root], prava: { soukrome: true, texty: true, poznamky: !!config.poznamky } };
export const stranky = site.stranky ?? null;
/** „Co je nového“: vydání webu od nejnovějšího (tools/vydani.py). */
export const novinky = site.novinky ?? [];
/** Adresa zajímavosti: kotva jejího oddílu (podle pořadí `i`, nebo podle nadpisu); bez shody celá stránka. */
export const zajimavostHref = (h2, { i, title }) => {
  const h = i === undefined ? h2.find((x) => x.text === title) : h2[i];
  return h ? `/zajimavosti/#${h.slug}` : '/zajimavosti/';
};
/** Zdroje pod příběhem podle slugu ('' = jediný příběh): [{ zapis: klíč } | { text }] (tools/zdroje_pribehu.py). */
export const zdrojePribehu = site.zdrojePribehu ?? {};
/** Přehled příjmení (tools/prijmeni.py). */
export const prijmeni = site.prijmeni ?? { seznam: [], bez: 0 };
/** Co ještě najít (tools/co_najit.py); bez práva denik prázdné. */
export const najit = site.najit ?? { polozky: [], zbytek: 0 };
export const hledame = site.hledame ?? { rodina: [], prameny: [], otevrene: [] };
/** Počet rodů slovem pro nadpisy („Osm rodů“). */
export const linesTitle = (n) => (['Žádný rod', 'Jeden rod', 'Dva rody', 'Tři rody', 'Čtyři rody', 'Pět rodů', 'Šest rodů', 'Sedm rodů', 'Osm rodů'][n] ?? `${n} rodů`);
export const root = people[site.root];
export const records = Object.fromEntries(site.records.map((r) => [r.key, r]));
export const recordList = site.records;
export const byK = Object.fromEntries([
  ...Object.values(people).filter((p) => !p.extra).map((p) => [p.k, p]),   // extra = osoba z RODINA (k=0)
  ...Object.entries(site.aliases ?? {}).map(([k, slug]) => [Number(k), people[slug]]),
]);
export const lineByK = Object.fromEntries(Object.values(lines).map((l) => [l.k, l]));
// Místo v grafu předků: { k, p }. U přímé linie rodiče podle Kekulého čísla (2k, 2k+1 – ukáže i předka za mezerou),
// u osoby z RODINA (k = 0) podle odkazů otec/matka z exportu (p.parents); od přímého předka se pak jde zase po číslech.
export const slot = (p) => ({ k: p && !p.extra ? p.k : 0, p: p ?? null });
// Předek zapsaný dvakrát (SAME): pod druhým číslem rodiče nejsou, pokračuje se od jeho hlavního čísla.
export function rodiceSlotu({ k, p }) {
  const c = k && p && !p.extra ? p.k : k;
  if (c) return [{ k: 2 * c, p: byK[2 * c] ?? null }, { k: 2 * c + 1, p: byK[2 * c + 1] ?? null }];
  return (p?.parents ?? [null, null]).map((s) => slot(s ? people[s] : null));
}
export const hloubka = (sl) => { const [a, b] = rodiceSlotu(sl); return a.p || b.p ? 1 + Math.max(hloubka(a), hloubka(b)) : 0; };
export const znamych = (sl) => { if (!sl.p) return 0; const [a, b] = rodiceSlotu(sl); return 1 + znamych(a) + znamych(b); };

// Titulek stránky osoby: jméno a roky; kdo má stejné jméno a žádné roky jako někdo jiný, pozná se podle dítěte nebo vztahu
const jmenoRoky = (p) => [p.name, p.years].filter(Boolean).join(' ');
const pocty = new Map();
for (const p of Object.values(people)) pocty.set(jmenoRoky(p), (pocty.get(jmenoRoky(p)) ?? 0) + 1);
export const titulekOsoby = (p) => {
  if (pocty.get(jmenoRoky(p)) < 2) return jmenoRoky(p);
  const dite = people[p.child ?? p.children?.[0]];
  return `${jmenoRoky(p)} (${dite ? `dítě: ${jmenoRoky(dite)}` : p.rel})`;
};
export const velke = (t) => t.charAt(0).toLocaleUpperCase('cs') + t.slice(1);

/** Osoby, které mají řádek na časové ose (/osa/#<slug>). */
export const naOse = new Set((timeline?.rows ?? []).map((r) => r.slug));

export const href = {
  person: (slug) => `/osoba/${slug}/`,
  family: (id) => `/rodina/${id}/`,
  line: (slug) => `/rod/${slug}/`,
  record: (key) => `/zdroj/${key}/`,
  place: (slug) => `/misto/${slug}/`,
  dum: (id) => (dejiny.stavby?.[id] ? `/domy/${id}/` : `/domy/#${id}`),   // dům bez dějin má jen místo na mapě domů
};

/** Sortable number from dates like "12. 5. 1811", "3/1867", "12/1790", "1797". */
export function dateKey(date) {
  const y = (date.match(/\d{4}/) || ['9999'])[0];
  const parts = date.replace(y, '').match(/\d+/g) || [];
  const [d, m] = parts.length >= 2 ? [parts[0], parts[1]] : [0, parts[0] || 0];
  return Number(y) * 10000 + Number(m) * 100 + Number(d);
}

export const genName = (g) =>
  ['výchozí osoba', 'rodiče', 'prarodiče', 'praprarodiče'][g] ?? `${g}. generace (${'pra'.repeat(g - 1)}rodiče)`;

const UDALOST = { N: 'narození', O: 'sňatek', Z: 'úmrtí' };
/** Stav dokladů (tools/doklady.py): třída značky → co znamená; pořadí platí i pro legendu na stránce Předci. */
export const DOKLADY = {
  ano: 'doloženo zápisem', hledat: 'údaj známe, zápis zbývá dohledat', nezname: 'zatím neznáme nebo jen odhadujeme',
  pozadat: 'údaj známe, zápis není online – o výpis se žádá úřad nebo archiv', neni: 'zápis se nedochoval',
};
export const dokladPopis = (d, s) => `${UDALOST[d]}: ${DOKLADY[s]}`;
export const dokladNazev = (p) => ({ uplne: 'doloženo úplně', 'co-slo': 'doloženo, co šlo', castecne: 'doloženo částečně' })[p.dolozeno] ?? p.status;
/** Značky jen tam, kde něco zbývá (úplně doložená a skrytá osoba je nemá). */
export const ukazZnacky = (p) => p.doklady && Object.values(p.doklady).some((s) => s !== 'ano');

export const statusClass = (st) => ({ doc: 'st-doc', prob: 'st-prob', fam: 'st-fam', mh: 'st-mh' })[st] ?? 'st-unk';
