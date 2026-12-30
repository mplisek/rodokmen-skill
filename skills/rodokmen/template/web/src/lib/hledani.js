// Hledání osob, rodů, míst a příběhů podle názvu. Bez dat webu, ať jde zkoušet samostatně (vyhledavani.test.ts). Podle forku mosladil.
// Seznam připraví src/pages/hledat.json.js: [{ t: druh, n: název, u: adresa, p: popis, r: roky, k: další slova (obce, tvary jména v zápisech), g: generace }].

export const bezDiakritiky = (s) => String(s ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase();
export const slova = (s) => bezDiakritiky(s).match(/[\p{L}\d]+/gu) ?? [];
/** Slovo bez pádové nebo ženské koncovky, ať „Čepický“ najde i Čepickou a „Zbyslavi“ Zbyslav. */
const kmen = (s) => (s.length >= 5 ? s.replace(/(?:ovi|ove|ova|ou|[aeiouy])$/, '') : s);

const shoda = (hledane, seznam) => {
  let b = 0;
  for (const w of seznam) {
    if (w === hledane) return 4;
    if (w.startsWith(hledane)) b = Math.max(b, 3);
    else if (hledane.length >= 5 && !/^\d/.test(hledane) && w.startsWith(kmen(hledane))) b = Math.max(b, 2);
  }
  return b;
};

/** Položky, kterým sedí všechna hledaná slova, nejlepší shoda první, pak nejbližší generace. */
export function hledej(seznam, dotaz) {
  const q = slova(dotaz);
  if (!q.length) return [];
  const out = [];
  for (const x of seznam) {
    const nazev = (x._n ??= slova(x.n)), dal = (x._d ??= [...slova(x.r), ...slova(x.k)]);
    let body = 0;
    if (q.every((h) => { const a = shoda(h, nazev), c = a ? 0 : shoda(h, dal); body += a ? a * 2 : c; return a || c; })) out.push([body, x]);
  }
  return out.sort((a, b) => b[0] - a[0] || (a[1].g ?? 99) - (b[1].g ?? 99) || a[1].n.localeCompare(b[1].n, 'cs', { numeric: true })).map(([, x]) => x);
}
