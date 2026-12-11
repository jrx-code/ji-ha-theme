#!/usr/bin/env python3
"""Generate the Home Assistant theme pack for JI Engineering Style.

Single source of truth: ji-design-system/web/ji.css (base role tokens, light+dark)
and ji-design-system/themes/*.css (per-theme role-token overrides). We parse the
--ji-* role tokens, resolve var() references against the base palette, and map
them onto Home Assistant frontend variables, emitting one YAML with every theme,
each carrying light + dark modes.

No colour is invented here: every value traces to a --ji-* token in the CSS.
"""
import re, sys, pathlib

DS = pathlib.Path(sys.argv[1])          # ji-design-system dir
OUT = pathlib.Path(sys.argv[2])         # output yaml

CSS = (DS / "web" / "ji.css").read_text()

# ---- parse the base :root palette + light roles, and the forced dark roles ----
def block(text, selector):
    """Return the declaration body of `selector { ... }` (no nested braces here)."""
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", text)
    return m.group(1) if m else ""

def decls(body):
    d = {}
    for name, val in re.findall(r"(--ji-[a-z0-9-]+)\s*:\s*([^;]+);", body):
        d[name.strip()] = val.strip()
    return d

# base :root is the first {...} after ":root {" that holds the palette
base_root = block(CSS, ":root")
base_raw = decls(base_root)
dark_raw = decls(block(CSS, ':root[data-theme="dark"]'))

def resolve(d):
    """Resolve var(--ji-x) chains to a literal; leave non-var values as-is."""
    out = {}
    def r(v, seen=()):
        m = re.fullmatch(r"var\((--ji-[a-z0-9-]+)\)", v.strip())
        if not m:
            return v.strip()
        k = m.group(1)
        if k in seen or k not in d:
            return v.strip()
        return r(d[k], seen + (k,))
    for k, v in d.items():
        out[k] = r(v)
    return out

base_light = resolve(base_raw)
# base has no --ji-accent; base accent = brand azure
base_light.setdefault("--ji-accent", base_light.get("--ji-azure", "#189CE4"))

# dark roles overlay the light base (dark block carries literal hex)
base_dark = dict(base_light)
for k, v in resolve({**base_raw, **dark_raw}).items():
    if k in dark_raw:
        base_dark[k] = v
base_dark.setdefault("--ji-accent", base_dark.get("--ji-azure", "#189CE4"))

# ---- per-theme overrides ----
THEMES = [
    ("JI Engineering", None, "Brand blue #1557C0 — the default JI identity."),
    ("JI Baltic",   "baltic",   "Baltic sea teal + amber."),
    ("JI Forest",   "forest",   "Pine green + copper."),
    ("JI Graphite", "graphite", "Graphite + cyan — panels/monitoring."),
    ("JI Copper",   "copper",   "Steel slate + copper — maker/engineering."),
    ("JI Nord",     "nord",     "Frost + aurora."),
    ("JI Terminal", "terminal", "Phosphor green — dev/logs, dark-first."),
]

# Card finish set with the theme alone (no card-mod): a solid surface plus an
# inset shadow that lights the top of the card. A gradient cannot go into
# ha-card-background, because the calendar panel and the automation trace graph
# read that variable as background-color. ji-card-* mirror the values for the
# JI Style panel.
CARD_FINISH = {
    "JI Engineering": {
        "light": ("#F5F7FA",
                  "inset 0 48px 40px -32px #FFFFFF, 0 1px 2px rgba(16, 24, 40, .08)"),
        "dark": ("#161A20",
                 "inset 0 1px 0 rgba(255, 255, 255, .07), inset 0 48px 40px -32px #1E232C, "
                 "0 1px 2px rgba(0, 0, 0, .45)"),
    },
}

# Dashboard wallpaper for the palette themes: a photo per mode, copied to
# /config/www/ji/photos/ (README). The page colour stays as the last layer, so a
# missing file leaves the plain background instead of a blank one.
PHOTO = {
    "JI Engineering": "engineering", "JI Forest": "forest", "JI Graphite": "graphite",
    "JI Copper": "copper", "JI Nord": "nord", "JI Terminal": "terminal",
}

def photo_rows(rows, name, mode):
    if name not in PHOTO:
        return rows
    page = dict(rows)["primary-background-color"]
    url = f"/local/ji/photos/{PHOTO[name]}-photo-{mode}.webp"
    return rows + [("lovelace-background", f"url('{url}') 60% center / cover no-repeat fixed, {page}")]

def finish_rows(rows, name, mode):
    if name not in CARD_FINISH:
        return rows
    surface, shadow = CARD_FINISH[name][mode]
    rows = [(k, v) for k, v in rows if k != "ha-card-background"]
    return rows + [
        ("ha-card-background", surface),
        ("ha-card-box-shadow", shadow),
        ("ji-card-surface", surface),
        ("ji-card-shadow", shadow),
    ]

# JI Baltic "Fala" (sea glass) with the theme alone: translucent card surface with a top
# highlight and a soft shadow, a white switch thumb on a teal track. The values come from
# ha_styles.fala() via the ji-st-* tokens; card-mod adds the blur and the wave edge on top.
def sea_glass_rows(rows, name, t):
    if name != "JI Baltic":
        return rows
    g_ = lambda k: t[f"--ji-{k}"]
    replace = {
        "ha-card-background": g_("st-panel"),
        "ha-card-border-color": g_("st-edge"),
    }
    rows = [(k, replace.get(k, v)) for k, v in rows]
    return rows + [
        ("ha-card-box-shadow", g_("st-card-shadow")),
        ("ji-card-surface", g_("st-panel")),
        ("ji-card-shadow", g_("st-card-shadow")),
        ("ha-switch-checked-background-color", g_("primary")),
        ("ha-switch-checked-border-color", g_("primary")),
        ("ha-switch-checked-thumb-background-color", "#FFFFFF"),
        ("ha-switch-checked-thumb-border-color", "#FFFFFF"),
    ]

def palette_overrides(slug):
    tcss = (DS / "themes" / f"{slug}.css").read_text()
    l_over = resolve(decls(block(tcss, f':root[data-ji-theme="{slug}"]')))
    d_over = resolve(decls(block(tcss, f':root[data-ji-theme="{slug}"][data-theme="dark"]')))
    return l_over, d_over

def theme_modes(slug):
    if slug is None:
        return dict(base_light), dict(base_dark)
    light, dark = palette_overrides(slug)
    return base_light | light, base_dark | dark

def hexrgb(v):
    v = v.strip()
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", v)
    if not m:
        return None
    h = m.group(1)
    return f"{int(h[0:2],16)}, {int(h[2:4],16)}, {int(h[4:6],16)}"

def g(t, k, fallback="#000000"):
    return t.get(f"--ji-{k}", fallback)

def mode_vars(t, *, style=False):
    """Map resolved JI role tokens -> HA frontend variables for one mode."""
    primary = g(t, "primary"); accent = g(t, "accent"); onprim = g(t, "on-primary")
    surface = g(t, "surface"); onsurf = g(t, "on-surface")
    link = g(t, "link", primary)
    # Full styles can use a fill accent that is too light for text on a surface.
    sidebar_selected = link if style else primary
    rows = [
        # --- text ---
        ("primary-text-color", onsurf),
        ("secondary-text-color", g(t, "on-surface-variant")),
        ("text-primary-color", onprim),
        ("disabled-text-color", g(t, "outline")),
        # --- brand ---
        ("primary-color", primary),
        ("light-primary-color", g(t, "primary-container")),
        ("dark-primary-color", link),
        ("accent-color", accent),
        # --- backgrounds ---
        ("primary-background-color", g(t, "bg")),
        ("secondary-background-color", g(t, "surface-variant")),
        ("card-background-color", surface),
        ("ha-card-background", surface),
        ("ha-card-border-color", g(t, "outline-variant")),
        ("divider-color", g(t, "outline-variant")),
        ("app-header-background-color", surface),
        ("app-header-text-color", onsurf),
        ("app-header-selection-bar-color", primary),
        # --- sidebar ---
        ("sidebar-background-color", surface),
        ("sidebar-text-color", g(t, "on-surface-variant")),
        ("sidebar-icon-color", g(t, "on-surface-variant")),
        ("sidebar-selected-text-color", sidebar_selected),
        ("sidebar-selected-icon-color", sidebar_selected),
        # --- icons / states ---
        ("state-icon-color", g(t, "on-surface-variant")),
        ("state-icon-active-color", primary),
        ("state-active-color", primary),
        ("paper-item-icon-color", g(t, "on-surface-variant")),
        ("paper-item-icon-active-color", primary),
        # --- toggles / sliders ---
        ("switch-checked-color", primary),
        ("switch-checked-button-color", primary),
        ("switch-checked-track-color", g(t, "primary-container")),
        ("switch-unchecked-button-color", g(t, "on-surface-variant")),
        ("switch-unchecked-track-color", g(t, "outline")),
        ("paper-toggle-button-checked-button-color", primary),
        ("paper-toggle-button-checked-bar-color", primary),
        ("paper-slider-active-color", primary),
        ("paper-slider-knob-color", primary),
        # --- semantics ---
        ("error-color", g(t, "danger-btn")),
        ("warning-color", g(t, "warning")),
        ("success-color", g(t, "success")),
        ("info-color", g(t, "info")),
        # --- material (mdc) ---
        ("mdc-theme-primary", primary),
        ("mdc-theme-secondary", accent),
        ("mdc-theme-on-primary", onprim),
        ("mdc-theme-surface", surface),
        ("mdc-theme-on-surface", onsurf),
        # --- label badges ---
        ("label-badge-background-color", surface),
        ("label-badge-text-color", onsurf),
        ("label-badge-red", g(t, "danger-btn")),
        ("label-badge-green", g(t, "success")),
        ("label-badge-blue", g(t, "info")),
        ("label-badge-yellow", g(t, "warning")),
        # --- tables / code ---
        ("table-row-background-color", surface),
        ("table-row-alternative-background-color", g(t, "surface-variant")),
        ("code-editor-background-color", g(t, "surface-variant")),
        # --- rgb variants (cards that need them) ---
        ("rgb-primary-color", hexrgb(primary) or "21, 87, 192"),
        ("rgb-accent-color", hexrgb(accent) or "24, 156, 228"),
        ("rgb-primary-text-color", hexrgb(onsurf) or "16, 24, 40"),
        ("rgb-card-background-color", hexrgb(surface) or "255, 255, 255"),
        # --- JI brand tokens exposed for custom cards / card-mod ---
        ("ji-primary", primary),
        ("ji-on-primary", onprim),
        ("ji-primary-container", g(t, "primary-container")),
        ("ji-on-primary-container", g(t, "on-primary-container")),
        ("ji-accent", accent),
        ("ji-bg", g(t, "bg")),
        ("ji-surface", surface),
        ("ji-on-surface", onsurf),
        ("ji-surface-variant", g(t, "surface-variant")),
        ("ji-on-surface-variant", g(t, "on-surface-variant")),
        ("ji-outline", g(t, "outline")),
        ("ji-outline-variant", g(t, "outline-variant")),
        ("ji-success", g(t, "success")), ("ji-success-bg", g(t, "success-bg")),
        ("ji-warning", g(t, "warning")), ("ji-warning-bg", g(t, "warning-bg")),
        ("ji-danger", g(t, "danger-btn")), ("ji-danger-bg", g(t, "danger-bg")),
        ("ji-info", g(t, "info")), ("ji-info-bg", g(t, "info-bg")),
    ]
    return rows

SANS = "'Manrope', 'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', 'SF Mono', 'Roboto Mono', ui-monospace, monospace"
MDC_FONT_KEYS = [
    "mdc-typography-body1-font-family", "mdc-typography-body2-font-family",
    "mdc-typography-subtitle1-font-family", "mdc-typography-subtitle2-font-family",
    "mdc-typography-caption-font-family", "mdc-typography-button-font-family",
    "mdc-typography-headline6-font-family", "mdc-typography-overline-font-family",
]

CARD_MOD_TICK = """
ha-card {
  position: relative;
  border: 1px solid var(--ha-card-border-color);
}
ha-card::after {
  content: "";
  position: absolute;
  left: 0;
  top: 16px;
  width: 3px;
  height: 20px;
  border-radius: 0 2px 2px 0;
  background: var(--ji-primary, var(--primary-color));
  z-index: 1;
  pointer-events: none;
}
"""

def q(v):
    """Quote a YAML scalar value."""
    return '"' + v.replace('"', '\\"') + '"'

def emit_theme(name, slug, desc, style_slug=None):
    style = None
    if style_slug:
        style = ha_styles.load(
            DS, style_slug, base_light, base_dark, decls, resolve, block,
            palette=palette_overrides(slug) if slug else None,
        )
    light, dark = style["modes"] if style else theme_modes(slug)
    sans = style["sans"] if style else SANS
    mono = style["mono"] if style else MONO
    heading = style["heading"] if style else None
    rc = style["rc"] if style else {"card": "8px", "btn": "5px"}
    L = []
    L.append(f'# {name} — {desc}')
    L.append(f'"{name}":')
    # ---- shared (mode-independent): fonts, radii, card look, card-mod tick ----
    L.append('  # typefaces (registered by ji-font.js via frontend.extra_module_url; falls back if absent)')
    L.append(f'  ji-font-sans: {q(sans)}')
    L.append(f'  ji-font-mono: {q(mono)}')
    if heading:
        L.append(f'  ji-font-heading: {q(heading)}')
    L.append('  ha-font-family-body: var(--ji-font-sans)')
    L.append('  ha-font-family-heading: ' + ('var(--ji-font-heading)' if heading else 'var(--ji-font-sans)'))
    L.append('  ha-font-family-longform: var(--ji-font-sans)')
    L.append('  primary-font-family: var(--ji-font-sans)')
    L.append('  paper-font-common-base_-_font-family: var(--ji-font-sans)')
    L.append('  code-font-family: var(--ji-font-mono)')
    for k in MDC_FONT_KEYS:
        L.append(f'  {k}: var(--ji-font-sans)')
    L.append(f'  # JI radii (buttons {rc["btn"]}, cards {rc["card"]})')
    L.append(f'  ha-card-border-radius: "{rc["card"]}"')
    if slug == "baltic":
        L.append(f'  ha-button-border-radius: "{rc["btn"]}"')
        L.append('  # sea glass (Fala): round tile icons, pill features and badges, lifted switch thumb')
        L.append('  ha-tile-icon-border-radius: "50%"')
        L.append(f'  ha-card-features-border-radius: "{rc["btn"]}"')
        L.append(f'  ha-badge-border-radius: "{rc["btn"]}"')
        L.append('  ha-switch-thumb-box-shadow: "0 2px 4px rgba(6, 48, 63, .35)"')
    small = "8px" if slug == "baltic" else rc["btn"]
    L.append(f'  mdc-shape-small: "{small}"')
    L.append(f'  mdc-shape-medium: "{rc["card"]}"')
    L.append(f'  mdc-shape-large: "{rc["card"]}"')
    L.append('  ha-card-border-width: "1px"')
    L.append(f'  button-card-border-radius: "{rc["card"] if slug == "baltic" else rc["btn"]}"')
    # card-mod: the channel-tick signature on every ha-card (ignored if card-mod absent)
    L.append(f'  card-mod-theme: "{name}"')
    L.append('  card-mod-card: |')
    for line in (style["cardmod"] if style else CARD_MOD_TICK).strip("\n").split("\n"):
        L.append('    ' + line)
    # ---- modes ----
    L.append('  modes:')
    for mode, t in (("light", light), ("dark", dark)):
        L.append(f'    {mode}:')
        rows = finish_rows(list(mode_vars(t, style=style is not None)), name, mode)
        for k, v in photo_rows(sea_glass_rows(rows, name, t), name, mode):
            L.append(f'      {k}: {q(v)}')
        if style:
            for k, v in style["extra"](t, mode):
                L.append(f'      {k}: {q(v)}')
    return "\n".join(L)

header = (
    "# =============================================================================\n"
    "# JI Engineering Style — Home Assistant theme pack\n"
    "# Generated from the design system's single source of truth:\n"
    "#   web/ji.css (base roles), themes/<name>.css (palettes), styles/<name>.css (styles).\n"
    "# Do not hand-edit: change tokens.json / the CSS and regenerate.\n"
    "#\n"
    "# Each theme carries light + dark modes (auto-follows HA's dark mode setting).\n"
    "# Colours, semantics and tight radii apply with the theme alone. Two optional\n"
    "# extras, both degrading silently if missing:\n"
    "#   * fonts   -> ji-font.js wired via frontend.extra_module_url (see README)\n"
    "#   * the channel-tick bar on cards -> lovelace-card-mod (HACS)\n"
    "# =============================================================================\n"
)
import ha_styles
blocks = [emit_theme(n, s, d, "baltic-ops" if s == "baltic" else None) for n, s, d in THEMES]
blocks += [emit_theme(n, None, d, slug) for n, slug, d in ha_styles.STYLES]
OUT.write_text(header + "\n" + "\n\n".join(blocks) + "\n")
print(f"wrote {OUT} ({len(blocks)} themes, {OUT.stat().st_size} bytes)")
