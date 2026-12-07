// injectManifest-config.js (run from repository root after `quarto render`)
module.exports = {
  globDirectory: '_site',
  globPatterns: [
    'site_libs/**/*.{js,css,woff,eot,ttf,woff2,asc,ico,json}',
    'images/favicons/*.{svg,png,webp}',
    'images/logo*.webp',
    'favicon.svg',
    '**/*.html'
  ],
  globIgnores: [
    '**/index.html.md',
    'google*.html',
    'yandex_*.html'
  ],
  swSrc: 'ws-src.js',
  swDest: '_site/sw.js'
};