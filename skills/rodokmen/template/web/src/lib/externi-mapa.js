// Odkazy na místo v mapě mimo web. Klíč ani skript třetí strany nepotřebují, poloha se odešle až klepnutím. Podle forku mosladil.
const bod = (n) => Number(n).toFixed(5);

/** [[popis, adresa]] pro bod na mapě. Mapy.com chce pořadí délka,šířka, Google šířka,délka. */
export const externiMapy = (lat, lon) => [
  ['Google Maps', `https://www.google.com/maps/search/?api=1&query=${bod(lat)}%2C${bod(lon)}`],
  ['Mapy.com', `https://mapy.com/fnc/v1/showmap?center=${bod(lon)},${bod(lat)}&zoom=14&marker=true`],
  ['Naplánovat cestu', `https://www.google.com/maps/dir/?api=1&destination=${bod(lat)}%2C${bod(lon)}`],
];

/** Tytéž odkazy jako HTML do okénka mapy (obsahuje jen čísla a pevné texty). */
export const externiMapyHtml = (lat, lon) => `<div class="ven">${externiMapy(lat, lon)
  .map(([popis, url]) => `<a href="${url.replace(/&/g, '&amp;')}" target="_blank" rel="noopener noreferrer">${popis}</a>`).join(' · ')}</div>`;

const rad = (x) => (x * Math.PI) / 180;
const km = (a, b) => 12742 * Math.asin(Math.sqrt(Math.sin(rad(b.lat - a.lat) / 2) ** 2
  + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lon - a.lon) / 2) ** 2));
const DALEKO = 500;   // km; dál než jednodenní cesta, za oceán trasa ani nevede

/** Pořadí místa v životě: narození, pak podle prvního roku v údaji (bydliště bez roku hned po narození), úmrtí, hrob. */
const poradi = (x) => ({ birth: -1, death: 9998, grave: 9999 })[x.t] ?? Number(x.text.match(/\b1[4-9]\d\d\b|\b20\d\d\b/)?.[0] ?? 0);

/** Výlet po místech života z mapky osoby (pins z export_web.py): { mista, km (vzdušnou čarou), vynechano, odkazy }.
 *  Každé místo jen jednou; místa daleko od ostatních se vynechají. null = nejsou aspoň dvě místa na cestu. */
export function vyletPoStopach(pins) {
  const vse = [...pins].sort((a, b) => poradi(a) - poradi(b))   // řazení je stabilní, shodné roky zůstanou, jak jsou v údajích
    .filter((x, i, v) => v.findIndex((y) => y.lat === x.lat && y.lon === x.lon) === i);
  const blizka = vse.map((a) => vse.filter((b) => km(a, b) <= DALEKO)).reduce((a, b) => (b.length > a.length ? b : a), []);
  const mista = blizka.slice(0, 11);   // Google Maps: start, cíl a nejvýš 9 zastávek
  if (mista.length < 2) return null;
  const delka = mista.slice(1).reduce((s, m, i) => s + km(mista[i], m), 0);
  const [start, cil, mezi] = [mista[0], mista.at(-1), mista.slice(1, -1)];
  const g = (m) => `${bod(m.lat)},${bod(m.lon)}`, s = (m) => `${bod(m.lon)},${bod(m.lat)}`;
  const mapy = (druh) => `https://mapy.com/fnc/v1/route?mapset=${druh === 'car_fast' ? 'basic' : 'outdoor'}&start=${s(start)}&end=${s(cil)}&routeType=${druh}${mezi.length ? `&waypoints=${mezi.map(s).join(';')}` : ''}`;
  return {
    mista, km: Math.round(delka), vynechano: vse.filter((m) => !mista.includes(m)),
    odkazy: [
      ['Google Maps', `https://www.google.com/maps/dir/?api=1&origin=${encodeURIComponent(g(start))}&destination=${encodeURIComponent(g(cil))}${mezi.length ? `&waypoints=${encodeURIComponent(mezi.map(g).join('|'))}` : ''}&travelmode=driving`],
      ['Mapy.com autem', mapy('car_fast')],
      ...(delka <= 80 ? [['na kole', mapy('bike_road')]] : []),
      ...(delka <= 25 ? [['pěšky', mapy('foot_hiking')]] : []),
    ],
  };
}
