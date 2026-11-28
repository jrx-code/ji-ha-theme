/* JI Engineering Style — registers the theme's typefaces. Nothing else.
 *
 * A Home Assistant theme is a list of CSS variables, and `@font-face` cannot be
 * one: a family has to be registered from the document, never from a card's
 * shadow root. So the faces ship as this module, wired through the frontend's
 * own hook for exactly this, `extra_module_url`:
 *
 *   frontend:
 *     themes: !include_dir_merge_named themes
 *     extra_module_url:
 *       - /local/ji/ji-font.js?v=2
 *
 * It loads on every frontend page, dialogs included, and styles nothing — where
 * the faces are used is the theme's decision (ha-font-family-*, mdc-*). Without
 * this module the stacks in the theme fall back to the system sans/mono and the
 * theme still works; it just stops using Manrope / JetBrains Mono.
 *
 * The faces of the four JI styles (IBM Plex Serif and Sans Condensed, Saira Stencil One,
 * Space Grotesk, Space Mono) are in the same request; the browser downloads a face only when a
 * theme uses it. Manrope and JetBrains Mono both carry the full Polish glyph set. They are
 * loaded from Google Fonts (the browser fetches them, not the HA host). For a
 * fully offline panel, self-host the .woff2 and swap the href below.
 */
(() => {
  if (window.__jiFont) return;
  window.__jiFont = true;

  const links = [
    ['preconnect', 'https://fonts.googleapis.com'],
    ['preconnect', 'https://fonts.gstatic.com', true],
    ['stylesheet',
      'https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600'
        + '&family=IBM+Plex+Serif:ital,wght@0,600;1,500&family=IBM+Plex+Sans+Condensed:wght@400;500;600;700'
        + '&family=Saira+Stencil+One&family=Space+Grotesk:wght@400;500;700&family=Space+Mono:wght@400;700&display=swap'],
  ];
  for (const [rel, href, crossorigin] of links) {
    const el = document.createElement('link');
    el.rel = rel;
    el.href = href;
    if (crossorigin) el.crossOrigin = 'anonymous';
    el.className = 'ji-font';
    document.head.appendChild(el);
  }
})();
