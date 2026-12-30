// Blízké značky na mapě se spojí do jedné, aby se jejich plochy nepřekrývaly a šly trefit prstem (components/FamilyMap.astro).

/** body: [{ x, y, vaha, … }] v pixelech; velikost(vaha) = strana plochy značky. Vrací skupiny bodů, v každé první nejtěžší:
    ten určuje místo i velikost, takže spojená značka neroste a nepřitahuje další. */
export function shluky(body, velikost) {
  const out = [];
  for (const b of [...body].sort((p, q) => q.vaha - p.vaha)) {
    const s = out.find(([h]) => Math.max(Math.abs(h.x - b.x), Math.abs(h.y - b.y)) < (velikost(h.vaha) + velikost(b.vaha)) / 2);
    if (s) s.push(b); else out.push([b]);
  }
  return out;
}
