[![Netlify Status](https://api.netlify.com/api/v1/badges/95286b11-d57b-4e5b-89d2-ec4ed92cdd84/deploy-status)](https://app.netlify.com/sites/dfolio-website/deploys)

# dfolio's Personal Website (`dfolio.fr`)

Source repository for the personal and academic website of **David Folio** (Associate Professor / *Dr. Habil* at INSA Centre Val de Loire, researching in microrobotics), built with [**Quarto**](https://quarto.org/).

- **Live site:** <https://dfolio.fr>
- **Legacy site:** <http://dfolio.free.fr> (migration / archival status)

## Project Structure

- `_quarto.yml` — Main Quarto website configuration, navigation, sidebars, HTML/SCSS theming, and metadata.
- `index.qmd` — Homepage configuration, profile links, and main section grid (`Teaching`, `Research`, `Publications`, `Posts`).
- `about/`, `teaching/`, `research/`, `publications/`, `posts/` — Site content and Quarto source documents (`.qmd`).
- `html/` & `scss/` — Custom HTML templates/partials and Sass stylesheets.
- `workbox-config.js` & `injectManifest-config.js` — Service worker / offline precaching configuration.


## Prerequisites & Local Development

1. Install [Quarto](https://quarto.org/docs/get-started/).
2. Preview the site locally (default port `8080` in `_quarto.yml`):
   
   ```bash
   quarto preview
   ```

3. Render the full site for production:

   ```bash
   quarto render
   ```

4. Render the site and inject the Workbox precache manifest from `ws-src.js` into `_site/sw.js` (published to Netlify):
   
   ```bash
   npx workbox injectManifest injectManifest-config.js
   ```

   
## License & Attribution

- Content and site licensing details are documented in [`about/license.qmd`](about/license.qmd) (CC BY 4.0 where applicable).
- Privacy information is documented in [`about/privacy.qmd`(about/privacy.qmd).

----

```{terminal}
quarto publish quarto-pub  --profile quarto-pub
```

## Watermark

To add a watermark to a batch of images:

```{terminal}
magick mogrify  -path m -background transparent -fill grey -font Calibri -size 140x80 -pointsize 14 -gravity southeast -annotate +0+0 '© 2024, D. Folio, https://dfolio.fr' *.webp
```

## Service worker

```{terminal}
cd _site
npx workbox generateSW ../workbox-config.js
```
