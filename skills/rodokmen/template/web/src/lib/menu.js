// Položky menu ve skupinách (components/Menu.astro). Položka je jen u stránky, která má v této verzi webu data
// (site.stranky z export_web.py; starší data bez něj = výchozí hodnota). Prázdná skupina se vynechá, skupina s jednou
// stránkou je rovnou odkaz. `pod` = začátky adres podřízených stránek, u kterých se zvýrazní skupina nebo položka.
export function polozkyMenu({ stranky, config = {}, domy = false, path = '/' }) {
  const ma = (k, vychozi = true) => (stranky ? !!stranky[k] : vychozi);
  const pribeh = config.pribeh?.menu || (config.maVicePribehu ? 'Příběhy' : 'Příběh rodu');
  const skupiny = [
    { nazev: 'Rodokmen', ikona: 'predci', pod: ['/osoba/', '/rodina/'], polozky: [
      ma('vejir') && ['/vejir/', 'Vějíř'], ma('predci') && ['/predci/', 'Předci'], ma('rody') && ['/rody/', 'Rody', '/rod/'],
      ma('osa') && ['/osa/', 'Časová osa']] },
    { nazev: 'Lidé', ikona: 'lide', polozky: [
      ma('osobnosti') && ['/osobnosti/', 'Osobnosti'], ma('jmena') && ['/jmena/', 'Jména'], ma('prijmeni', false) && ['/prijmeni/', 'Příjmení']] },
    { nazev: 'Místa', ikona: 'mapa', pod: ['/misto/', '/dum/'], polozky: [ma('mapa') && ['/mapa/', 'Mapa'], domy && ['/domy/', 'Domy']] },
    { nazev: 'Příběhy', ikona: 'pribehy', polozky: [
      ma('pribeh', config.maPribeh) && ['/pribehy/', pribeh], ma('zajimavosti') && ['/zajimavosti/', 'Zajímavosti'],
      ma('statistiky') && ['/statistiky/', 'Statistiky'], ma('novinky', false) && ['/novinky/', 'Co je nového']] },
    { nazev: 'Prameny', ikona: 'zapisy', polozky: [
      ma('zapisy') && ['/zapisy/', 'Zápisy', '/zdroj/'], ma('dokumenty', false) && ['/dokumenty/', 'Dokumenty'],
      ma('hledame') && ['/hledame/', 'Co hledáme'], ma('najit', false) && ['/co-najit/', 'Co ještě najít'],
      ma('poznamky', !!config.poznamky) && ['/poznamky/', 'Poznámky']] },
  ];
  return skupiny.map((s, i) => {
    const polozky = s.polozky.filter(Boolean).map(([url, nazev, pod]) => ({
      url, nazev, ikona: url.slice(1, -1) === 'co-najit' ? 'najit' : url.slice(1, -1), current: path === url ? 'page' : path.startsWith(url) || (pod && path.startsWith(pod)) ? 'true' : undefined,
    }));
    return { id: `menu-${i + 1}`, nazev: s.nazev, ikona: s.ikona, polozky, aktivni: polozky.some((p) => p.current) || (s.pod ?? []).some((a) => path.startsWith(a)) };
  }).filter((s) => s.polozky.length);
}
