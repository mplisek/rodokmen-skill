// Vějíř výchozí osoby jako obrázek na úvod: v HTML by úvodní stránku několikanásobně zvětšil. Bez odkazových ploch, ty by bez stylů
// zakryly kresbu.
import fan from '../generated/fan.svg?raw';
export function GET() {
  return new Response(fan.replace(/<g class="fan-links">.*?<\/g>/s, ''), { headers: { 'Content-Type': 'image/svg+xml; charset=utf-8' } });
}
