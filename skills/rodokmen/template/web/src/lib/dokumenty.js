// Rodinné dokumenty (data/dokumenty.json): druh, rok, řazení a skládání stran do jedné karty. Pole druh, datum, nazev, skupina
// a strana jsou nepovinná; bez nich se dokument zařadí do „Ostatní“ a podle prvního letopočtu v popisu.
import { rokZTextu, podleRoku } from './razeni.js';

const DRUHY = [
  ['Fotografie', { foto: 'fotografie', fotografie: 'fotografie', hrob: 'hrob' }],
  ['Dopisy a vzpomínky', { dopis: 'dopis', vzpominka: 'vzpomínky', denik: 'deník', pohlednice: 'pohlednice' }],
  ['Úřední doklady', { rodny_list: 'rodný list', krestni_list: 'křestní list', oddaci_list: 'oddací list', umrtni_list: 'úmrtní list', vysvedceni: 'vysvědčení',
    vypis: 'výpis', smlouva: 'smlouva', prukaz: 'průkaz', doklad: 'doklad' }],
  ['Parte a oznámení', { parte: 'parte', oznameni: 'oznámení' }],
  ['Noviny', { noviny: 'noviny' }],
  ['Kroniky a paměti', { kronika: 'kronika', pameti: 'paměti' }],
  ['Rodinná schémata', { schema: 'schéma' }],
];
/** Druh dokumentu: { poradi, oddil, nazev }; neznámý druh jde do Ostatních se svým jménem. */
export function druhDokumentu(d) {
  const i = DRUHY.findIndex(([, x]) => Object.hasOwn(x, d.druh ?? ''));
  return i < 0 ? { poradi: DRUHY.length, oddil: 'Ostatní', nazev: (d.druh ?? '').replaceAll('_', ' ') } : { poradi: i, oddil: DRUHY[i][0], nazev: DRUHY[i][1][d.druh] };
}
export const rokDokumentu = (d) => rokZTextu(d.datum) || rokZTextu(d.caption);
export const nazevDokumentu = (d) => d.nazev || d.caption || druhDokumentu(d).nazev || 'Dokument';

/** Karty od nejstarší: [{ d: první strana, strany: [všechny strany v pořadí] }]. Strany spojuje pole skupina. */
export function karty(docs) {
  const skupiny = new Map();
  for (const d of docs) {
    const klic = d.skupina ? `s:${d.skupina}` : `d:${d.img}`;
    skupiny.set(klic, [...(skupiny.get(klic) ?? []), d]);
  }
  return podleRoku([...skupiny.values()].map((s) => {
    const strany = [...s].sort((a, b) => (Number(a.strana) || 9999) - (Number(b.strana) || 9999));
    return { d: strany[0], strany };
  }), (k) => rokDokumentu(k.d));
}
