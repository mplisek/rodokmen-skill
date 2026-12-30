// Odkazy na osoby v Markdownu. Bez dat webu, ať jde zkoušet samostatně (vyhledavani.test.ts).
/** Slugy osob, na které text odkazuje, každý jednou. */
export const osobyVTextu = (md) => [...new Set([...String(md ?? '').matchAll(/\]\(\/osoba\/([^/)\s#]+)\/?(?:#[^)\s]*)?\)/g)].map((m) => m[1]))];
/** Oddíly „## “ v pořadí stránky (bez úvodu). */
export const oddily = (md) => String(md ?? '').split(/^## /m).slice(1);
