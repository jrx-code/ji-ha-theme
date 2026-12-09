"""The four JI styles as Home Assistant themes.

Source: ji-design-system/styles/<slug>.css, the generated token block (from styles.json).
A style is more than a palette: it also sets the faces, the radii, the dashboard background
(lovelace-background) and the card look (card-mod). Every colour traces to a --ji-* or
--ji-st-* token of the style; the background patterns reuse the tiles of the web CSS.

Only static parts reach HA: the moving layers of styles/ji-styles.js (waves, direction finding,
nodes, the VU needle ballistics) need page JS. The Instrument edge VU scale is drawn as a static
scale with a needle that swings up on hover (CSS transition with a small overshoot).
"""
import re
import urllib.parse

STYLES = [
    ("JI Khaki Field", "khaki-field", "Style: staff map sheet, contour lines, km grid, hazard tape on hover."),
    ("JI Liquid HUD", "liquid-hud", "Style: kiosk, radial blue field, waves, HUD corner brackets."),
    ("JI Instrument", "instrument", "Style: device panel, mm grid, screws, edge VU scale."),
]


def _url(css, needle):
    m = re.search(r"url\('(data:image/svg\+xml,[^']+)'\)", css[css.index(needle):])
    return m.group(1)


def _vu(ink, acc):
    """Static edge VU scale -20..+3 VU, same deflection law as ji-styles.js."""
    defl = lambda db: (10 ** (db / 20) - .1) / (10 ** .15 - .1)
    z = defl(0) * 100
    parts = [f'<line x1="0" y1="9" x2="{z:.1f}" y2="9" stroke="{ink}" stroke-opacity=".55"/>',
             f'<line x1="{z:.1f}" y1="9" x2="100" y2="9" stroke="{acc}" stroke-width="2"/>']
    for db in (-20, -10, -7, -5, -3, -2, -1, 0, 1, 2, 3):
        x = defl(db) * 100
        big = db in (-20, -10, 0, 3)
        parts.append(f'<line x1="{x:.1f}" y1="{9 - (5 if big else 3)}" x2="{x:.1f}" y2="9" '
                     f'stroke="{acc if db >= 0 else ink}" stroke-opacity=".55"/>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 10" preserveAspectRatio="none">'
           '<g vector-effect="non-scaling-stroke" fill="none">'
           + "".join(p.replace("/>", ' vector-effect="non-scaling-stroke"/>') for p in parts) + "</g></svg>")
    return "url(\"data:image/svg+xml," + urllib.parse.quote(svg, safe=" =:/,") + "\")"


CARD = {
    "baltic-ops": """
ha-card {
  position: relative;
  border: 1px solid var(--ji-outline);
  background: var(--ji-st-panel);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
}
ha-card::after {
  content: "";
  position: absolute;
  left: 0;
  top: 16px;
  width: 3px;
  height: 20px;
  border-radius: 0 2px 2px 0;
  background: var(--ji-primary);
  z-index: 1;
  pointer-events: none;
}
""",
    "khaki-field": """
@keyframes ji-st-tape { to { background-position: 12px 0; } }
ha-card {
  position: relative;
  overflow: hidden;
  background: var(--ji-st-panel);
  border: 1.5px solid var(--primary-text-color);
  box-shadow: 0 0 0 3px var(--card-background-color), 0 0 0 4px var(--ji-outline);
}
ha-card::after {
  content: "";
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 4px;
  pointer-events: none;
  z-index: 1;
  background: linear-gradient(-45deg, var(--ji-st-haz) 25%, #1B1B12 25% 50%, var(--ji-st-haz) 50% 75%, #1B1B12 75%) 0 0 / 12px 12px;
  transform: scaleX(0);
  transform-origin: left;
  transition: transform .35s cubic-bezier(.2,.8,.2,1);
  animation: ji-st-tape 1.4s linear .35s infinite paused;
}
ha-card:hover::after, ha-card:focus-within::after {
  transform: scaleX(1);
  animation-play-state: running;
}
@media (prefers-reduced-motion: reduce) {
  ha-card::after { animation: none; transition: none; }
}
:host(hui-heading-card) ha-card::after { display: none; }
""",
    "liquid-hud": """
ha-card {
  position: relative;
  border: 1px solid var(--ji-outline);
  background:
    linear-gradient(var(--ji-primary), var(--ji-primary)) 10px 10px / 14px 1.5px no-repeat,
    linear-gradient(var(--ji-primary), var(--ji-primary)) 10px 10px / 1.5px 14px no-repeat,
    linear-gradient(var(--ji-primary), var(--ji-primary)) calc(100% - 10px) calc(100% - 10px) / 14px 1.5px no-repeat,
    linear-gradient(var(--ji-primary), var(--ji-primary)) calc(100% - 10px) calc(100% - 10px) / 1.5px 14px no-repeat,
    var(--ji-st-panel);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
}
""",
    "instrument": """
ha-card {
  position: relative;
  overflow: hidden;
  border: 1px solid var(--ji-outline);
  padding-bottom: 14px;
  box-sizing: border-box;
  background:
    radial-gradient(circle at 9px 9px, var(--ji-outline) 2.5px, transparent 3px),
    radial-gradient(circle at calc(100% - 9px) 9px, var(--ji-outline) 2.5px, transparent 3px),
    radial-gradient(circle at 9px calc(100% - 9px), var(--ji-outline) 2.5px, transparent 3px),
    radial-gradient(circle at calc(100% - 9px) calc(100% - 9px), var(--ji-outline) 2.5px, transparent 3px),
    var(--ji-st-vu) 20px calc(100% - 4px) / calc(100% - 40px) 10px no-repeat,
    var(--ji-st-panel);
}
ha-card::before {
  content: "";
  position: absolute;
  bottom: 4px;
  left: calc(20px - 3.5px + (100% - 40px) * .02);
  width: 7px;
  height: 10px;
  z-index: 1;
  pointer-events: none;
  background: var(--ji-primary);
  clip-path: polygon(0 0, 100% 0, 57% 45%, 57% 100%, 43% 100%, 43% 45%);
  transition: left .32s cubic-bezier(.3, 1.25, .6, 1);
}
ha-card:hover::before, ha-card:focus-within::before {
  left: calc(20px - 3.5px + (100% - 40px) * .74);
}
@media (prefers-reduced-motion: reduce) {
  ha-card::before { transition: none; }
}
:host(hui-heading-card) ha-card::before { display: none; }
""",
}


def load(DS, slug, base_light, base_dark, decls, resolve, block, *, palette=None):
    css = (DS / "styles" / f"{slug}.css").read_text()
    sel = f':root[data-ji-style="{slug}"]'
    l_raw = decls(block(css, sel))
    d_raw = decls(block(css, f'{sel}[data-theme="dark"]'))
    palette_light, palette_dark = palette if palette else ({}, {})
    light = resolve(base_light | l_raw | palette_light)
    dark = resolve(base_dark | l_raw | d_raw | palette_dark)
    g = lambda t, k: t[f"--ji-{k}"]

    contour = _url(css, "mask:url(") if slug == "khaki-field" else None
    wave = _url(css, "background:url(") if slug == "liquid-hud" else None

    def background(t):
        page = g(t, "st-page")
        if slug == "baltic-ops":
            return f"repeating-linear-gradient(120deg,transparent 0 15px,{g(t, 'st-hair')} 15px 16px), {page}"
        if slug == "khaki-field":
            c = contour.replace('stroke="%23000"', 'stroke="' + urllib.parse.quote(g(t, "st-contour")) + '"')
            grid = g(t, "st-grid")
            return (f"linear-gradient({grid} 1px,transparent 1px) 0 0/96px 96px, "
                    f"linear-gradient(90deg,{grid} 1px,transparent 1px) 0 0/96px 96px, "
                    f"url('{c}') 0 0/560px 560px repeat, {page}")
        if slug == "liquid-hud":
            return f"url('{wave}') 0 30vh/600px 46vh repeat-x, {page}"
        g1, g2 = g(t, "st-grid"), g(t, "st-grid2")
        return (f"linear-gradient({g2} 1px,transparent 1px) 0 0/40px 40px, linear-gradient(90deg,{g2} 1px,transparent 1px) 0 0/40px 40px, "
                f"linear-gradient({g1} 1px,transparent 1px) 0 0/8px 8px, linear-gradient(90deg,{g1} 1px,transparent 1px) 0 0/8px 8px, {page}")

    def extra(t, mode):
        rows = [(k[2:], v) for k, v in t.items() if k.startswith("--ji-st-")]
        rows.append(("lovelace-background", background(t)))
        if slug == "baltic-ops":
            rows.append(("ji-baltic-photo", f"url('/local/ji/baltic/sea-{mode}.webp')"))
            rows.extend(
                (f"ji-{role}", g(t, role))
                for role in ("accent-container", "on-accent-container")
            )
        if slug == "instrument":
            rows.append(("ji-st-vu", _vu(g(t, "on-surface"), g(t, "primary"))))
        return rows

    return {
        "modes": (light, dark),
        "sans": g(light, "font"), "mono": g(light, "mono"), "heading": g(light, "font-heading"),
        "rc": {"card": g(light, "rc-card"), "btn": g(light, "rc-card" if slug == "baltic-ops" else "rc-btn")},
        "cardmod": CARD[slug], "extra": extra,
    }
