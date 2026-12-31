import { defineConfig } from 'astro/config';

export default defineConfig({
  trailingSlash: 'always',
  build: { format: 'directory' },
  redirects: { '/dum/[id]': '/domy/[id]' },   // stránky domů byly do 0.13.1-fork.8 na /dum/…; poslané odkazy platí dál
  // Složka projektu může ležet za odkazem (junction/symlink, např. OneDrive přes C:\onedrive). Bez toho Vite porovná
  // dva zápisy téže cesty a stránky ztratí odkaz na styly (CSS).
  vite: { resolve: { preserveSymlinks: true } },
});
