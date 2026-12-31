// Přepisy a překlady zápisů pro stránku Zápisy: { klíč: [přepis, překlad] }. Načtou se až při rozbalení nebo hledání v textu, stránka
// by s nimi měla několik MB. Každý přístup má svůj soubor jen se svými zápisy.
import { recordList } from '../lib/data.js';
export function GET() {
  return new Response(JSON.stringify(Object.fromEntries(recordList.filter((r) => r.orig).map((r) => [r.key, [r.orig, r.cs]]))), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
