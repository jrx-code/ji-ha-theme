import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { activeTheme, backgroundCss } from "../custom_components/ji_style/frontend/background.js";

const catalog = JSON.parse(readFileSync(
  new URL("../custom_components/ji_style/frontend/catalog.json", import.meta.url), "utf8"));
const base = new URL("http://ha.local/ji_style_assets/background.js");

test("photo backgrounds become a fixed cover image for the mode", () => {
  const css = backgroundCss(catalog["JI Engineering"], "photo", "dark", base);
  assert.match(css, /^url\("http:\/\/ha\.local\/ji_style_assets\/engineering-photo-dark\.webp\?v=/);
  assert.match(css, /60% center \/ cover no-repeat fixed$/);
});

test("css backgrounds pass through and unknown keys fall back to the first", () => {
  assert.equal(backgroundCss(catalog["JI Baltic"], "lines", "light", base),
    catalog["JI Baltic"].backgrounds.lines.css.light);
  assert.match(backgroundCss(catalog["JI Engineering"], "removed", "light", base), /photo-light/);
  assert.equal(backgroundCss(undefined, "photo", "light", base), null);
});

test("every theme yields a background in both modes", () => {
  for (const [name, entry] of Object.entries(catalog)) {
    for (const key of Object.keys(entry.backgrounds)) {
      for (const mode of ["light", "dark"]) {
        assert.ok(backgroundCss(entry, key, mode, base), `${name} ${key} ${mode}`);
      }
    }
  }
});

test("the profile theme wins over the server default", () => {
  const themes = { default_theme: "JI Graphite", default_dark_theme: "JI Baltic", darkMode: true };
  assert.equal(activeTheme({ themes }), "JI Baltic");
  assert.equal(activeTheme({ themes: { ...themes, darkMode: false } }), "JI Graphite");
  assert.equal(activeTheme({ themes, selectedTheme: { theme: "JI Nord" } }), "JI Nord");
});
