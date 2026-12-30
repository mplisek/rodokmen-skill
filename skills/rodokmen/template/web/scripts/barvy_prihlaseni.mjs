// Přihlašovací stránka stojí mimo web, proto má barvy v sobě. Při sestavení dostane ty, které má projekt v global.css.

/** V prvním bloku :root stránky nahradí hodnoty proměnných, které má i :root ve stylech webu. */
export function barvyPrihlaseni(html, css) {
  const root = /:root\s*\{([^}]*)\}/;
  const barvy = Object.fromEntries([...(css.match(root)?.[1] ?? "").matchAll(/(--[\w-]+):\s*([^;<]+);/g)].map((m) => [m[1], m[2].trim()]));
  return html.replace(root, (blok) => blok.replace(/(--[\w-]+):\s*([^;]+);/g, (cele, jmeno) => (barvy[jmeno] ? `${jmeno}: ${barvy[jmeno]};` : cele)));
}
