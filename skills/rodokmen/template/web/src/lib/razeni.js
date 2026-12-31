// Společná pravidla řazení: podle času od nejstaršího, bez data na konec, při shodě zůstane původní pořadí.
/** První letopočet v textu (1000–2099), jinak 0. */
export const rokZTextu = (t) => Number(String(t ?? '').match(/(?<!\d)(1\d{3}|20\d{2})(?!\d)/)?.[0] ?? 0);

export const podleRoku = (seznam, rok) => seznam.map((x, i) => [x, rok(x) || 9999, i]).sort((a, b) => a[1] - b[1] || a[2] - b[2]).map(([x]) => x);

/** Období pro řazení podle času: „18|18. století“; bez roku „99|Bez data“. */
export const obdobi = (rok) => (rok ? `${Math.ceil(rok / 100)}|${Math.ceil(rok / 100)}. století` : '99|Bez data');

/** Skupiny položek [{ klic: „pořadí|nadpis“, rok }] v pořadí: podle čísla pořadí, uvnitř podle roku. */
export function skupiny(polozky) {
  const m = new Map();
  for (const p of podleRoku(polozky, (x) => x.rok)) m.set(p.klic, [...(m.get(p.klic) ?? []), p]);
  return [...m].sort((a, b) => Number(a[0].split('|')[0]) - Number(b[0].split('|')[0]))
    .map(([klic, clenove]) => ({ nadpis: klic.slice(klic.indexOf('|') + 1), clenove }));
}
