import { defineConfig } from 'vite';

/* Шрифты @fontsource: оставляем только нужные наборы символов (арабский, латиница, кириллица)
   и только .woff2 — WebView Android его поддерживает. Дубли .woff и вьетнамский/расширенные наборы
   раньше добавляли в APK ~1,5 МБ. */
const KEEP = /\/\* [\w-]+-(arabic|latin|cyrillic)-\d+-normal \*\//;
function slimFonts() {
  return {
    name: 'slim-fontsource',
    enforce: 'pre',
    transform(code, id) {
      if (!id.includes('@fontsource') || !id.endsWith('.css')) return null;
      const blocks = code.split(/(?=\/\* [\w-]+ \*\/\s*@font-face)/);
      const kept = blocks.filter(b => !/@font-face/.test(b) || KEEP.test(b));
      return kept.join('').replace(/,\s*url\([^)]+\.woff\)\s*format\(['"]woff['"]\)/g, '');
    },
  };
}

export default defineConfig({
  base: './',
  plugins: [slimFonts()],
  worker: { format: 'es' },
  build: {
    target: 'es2020',
    outDir: 'dist',
    assetsInlineLimit: 0,
    chunkSizeWarningLimit: 1200,
  },
  server: { host: true },
});
