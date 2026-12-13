// Applies the background chosen in JI Style to every dashboard view.
// Home Assistant reads --lovelace-background from the document, so the module sets it
// there while the active Home Assistant theme is the one selected in JI Style.

const moduleUrl = new URL(import.meta.url);
const query = `?v=${moduleUrl.searchParams.get("v") ?? ""}`;
const ids = {
  theme: moduleUrl.searchParams.get("theme"),
  background: moduleUrl.searchParams.get("background"),
};
const root = () => document.documentElement;
const PROPERTY = "--lovelace-background";
const states = {};
let catalog;
let applied = null;

export function backgroundCss(entry, key, mode, base = moduleUrl) {
  const backgrounds = entry?.backgrounds ?? {};
  const background = backgrounds[key] ?? Object.values(backgrounds)[0];
  if (!background) return null;
  const image = background.images?.[mode];
  if (image) {
    const url = new URL(image, base);
    url.search = query;
    return `url("${url.href}") ${background.position ?? "center"} / cover no-repeat fixed`;
  }
  return background.css?.[mode] ?? null;
}

export function activeTheme(hass) {
  const dark = Boolean(hass.themes?.darkMode);
  const chosen = hass.selectedTheme?.theme;
  if (chosen) return chosen;
  return (dark && hass.themes?.default_dark_theme) || hass.themes?.default_theme;
}

function update() {
  const hass = document.querySelector("home-assistant")?.hass;
  if (!hass || !catalog) return;
  const theme = states[ids.theme] ?? hass.states?.[ids.theme]?.state;
  const key = states[ids.background] ?? hass.states?.[ids.background]?.state;
  const mode = hass.themes?.darkMode ? "dark" : "light";
  const wanted = theme && activeTheme(hass) === theme ? backgroundCss(catalog[theme], key, mode) : null;
  const current = root().style.getPropertyValue(PROPERTY).trim();
  if (wanted) {
    if (current !== wanted) root().style.setProperty(PROPERTY, wanted);
    applied = wanted;
  } else if (applied) {
    if (current === applied) root().style.removeProperty(PROPERTY);
    applied = null;
  }
}

function onEntities(message) {
  for (const [id, value] of Object.entries(message.a ?? {})) states[id] = value.s;
  for (const [id, value] of Object.entries(message.c ?? {})) {
    if (value["+"]?.s !== undefined) states[id] = value["+"].s;
  }
  update();
}

async function start() {
  let hass;
  for (let tries = 0; tries < 600 && !hass?.connection; tries += 1) {
    hass = document.querySelector("home-assistant")?.hass;
    if (!hass?.connection) await new Promise((resolve) => setTimeout(resolve, 100));
  }
  if (!hass?.connection) return;
  const response = await fetch(new URL(`./catalog.json${query}`, moduleUrl));
  if (!response.ok) return;
  catalog = await response.json();
  // Theme changes, dark mode and our own writes all land on the root style attribute.
  new MutationObserver(update).observe(root(), { attributes: true, attributeFilter: ["style"] });
  hass.connection.subscribeMessage(onEntities, {
    type: "subscribe_entities",
    entity_ids: [ids.theme, ids.background].filter(Boolean),
  });
  update();
}

if (ids.theme && typeof document !== "undefined") start();
