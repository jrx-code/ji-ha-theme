#!/usr/bin/env python3
"""Build bundled appearance data from the generated JI HA theme pack."""

import argparse
import json
import re
import shutil
from html import escape
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

import yaml

PHOTO_BACKGROUNDS = {
    "JI Engineering": ("engineering", "Drafting table", "Stół kreślarski"),
    "JI Forest": ("forest", "Forest and ferns", "Las i paprocie"),
    "JI Graphite": ("graphite", "Graphite surfaces", "Powierzchnie grafitu"),
    "JI Copper": ("copper", "Copper substrate", "Podłoże miedziane"),
    "JI Nord": ("nord", "Glacial fjord", "Lodowy fiord"),
    "JI Terminal": ("terminal", "CRT glass", "Szkło kineskopu"),
}


def instrument_grid(mode, animated=False):
    """Draw the Instrument measurement grid from its existing style tokens."""
    page = escape(mode["ji-st-page"], quote=True)
    surface = escape(mode["ji-surface"], quote=True)
    minor = escape(mode["ji-st-grid"], quote=True)
    major = escape(mode["ji-st-grid2"], quote=True)
    ink = escape(mode["ji-on-surface"], quote=True)
    accent = escape(mode["ji-primary"], quote=True)
    ticks = " ".join(f"M{x} 992v{16 if x % 40 == 0 else 8}" for x in range(80, 481, 8))
    motion = ""
    if animated:
        motion = f"""
  <style>
    .sweep {{ animation: sweep 8s linear infinite; }}
    .node {{ animation: pulse 8s ease-out infinite; transform-box: fill-box; transform-origin: center; }}
    .node:nth-child(2) {{ animation-delay: -2.6s; }}
    .node:nth-child(3) {{ animation-delay: -5.2s; }}
    @keyframes sweep {{
      0% {{ opacity: 0; transform: translateX(0); }}
      12% {{ opacity: .68; }}
      89% {{ opacity: .68; }}
      100% {{ opacity: 0; transform: translateX(480px); }}
    }}
    @keyframes pulse {{
      0%, 74%, 100% {{ opacity: 0; transform: scale(.2); }}
      12% {{ opacity: .55; }}
      52% {{ opacity: 0; transform: scale(2.4); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .sweep, .node {{ display: none; animation: none; }}
    }}
  </style>
  <path class="sweep" d="M1330 778v140" fill="none" stroke="{accent}" stroke-width="2"/>
  <g fill="none" stroke="{accent}" stroke-width="1.5">
    <circle class="node" cx="760" cy="680" r="20"/>
    <circle class="node" cx="1000" cy="800" r="25"/>
    <circle class="node" cx="1160" cy="600" r="18"/>
  </g>"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
  <title>JI Instrument measurement grid</title>
  <defs>
    <linearGradient id="surface" x2="1" y2="1">
      <stop stop-color="{surface}"/>
      <stop offset="1" stop-color="{page}"/>
    </linearGradient>
    <pattern id="minor-grid" width="8" height="8" patternUnits="userSpaceOnUse">
      <path d="M.5 8V.5H8" fill="none" stroke="{minor}"/>
    </pattern>
    <pattern id="major-grid" width="40" height="40" patternUnits="userSpaceOnUse">
      <path d="M.5 40V.5H40" fill="none" stroke="{major}"/>
    </pattern>
  </defs>
  <rect width="1920" height="1080" fill="url(#surface)"/>
  <rect width="1920" height="1080" fill="url(#minor-grid)"/>
  <rect width="1920" height="1080" fill="url(#major-grid)"/>
  <g fill="none" stroke="{ink}" stroke-opacity=".23">
    <path d="M80 108V80h28m1704 0h28v28m0 864v28h-28m-1704 0H80v-28"/>
    <path d="M80 992H480 {ticks}"/>
    <path d="M1330 848h480M1570 768v160" stroke-dasharray="4 8"/>
    <rect x="1330" y="768" width="480" height="160" rx="4"/>
  </g>
  <g fill="none" stroke="{accent}" stroke-width="2" stroke-linecap="round">
    <path d="M400 992h80" opacity=".8"/>
    <path d="M1330 848h90l20-12 18 24 20-12h24l24-26 20 52 24-26h240" opacity=".64"/>
  </g>{motion}
</svg>
"""


def liquid_waves(mode, animated=False):
    """Draw the Liquid HUD radial field and ribbons from its style palette."""
    origin, middle, edge = re.findall(r"#[\dA-Fa-f]{6}", mode["ji-st-page"])
    accent = escape(mode["ji-accent"], quote=True)
    ring = escape(mode["ji-st-ring"], quote=True)
    motion = (
        """
  <style>
    .ribbons { animation: drift 16s ease-in-out infinite; }
    @keyframes drift {
      0%, 100% { transform: translate(0, 0); }
      50% { transform: translate(96px, -24px); }
    }
    @media (prefers-reduced-motion: reduce) { .ribbons { animation: none; } }
  </style>"""
        if animated
        else ""
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
  <title>JI Liquid HUD waves</title>{motion}
  <defs>
    <radialGradient id="field" cx="8%" cy="4%" r="104%">
      <stop stop-color="{origin}"/>
      <stop offset=".58" stop-color="{middle}"/>
      <stop offset="1" stop-color="{edge}"/>
    </radialGradient>
    <linearGradient id="ribbon-fill" x2="0" y2="1">
      <stop stop-color="{accent}" stop-opacity=".24"/>
      <stop offset="1" stop-color="{ring}" stop-opacity=".02"/>
    </linearGradient>
    <linearGradient id="wave-ink">
      <stop stop-color="{accent}" stop-opacity=".26"/>
      <stop offset=".58" stop-color="{accent}" stop-opacity=".62"/>
      <stop offset="1" stop-color="{ring}" stop-opacity=".78"/>
    </linearGradient>
  </defs>
  <rect width="1920" height="1080" fill="url(#field)"/>
  <g class="ribbons">
    <path d="M-240 620C230 535 560 908 1100 788S1650 508 2200 635V1160H-240Z"
          fill="url(#ribbon-fill)"/>
    <path d="M-240 780C296 602 570 965 1150 852S1710 674 2200 762V1160H-240Z"
          fill="url(#ribbon-fill)" opacity=".64"/>
    <g fill="none" stroke="url(#wave-ink)">
      <path d="M-240 620C230 535 560 908 1100 788S1650 508 2200 635" stroke-width="2.2"/>
      <path d="M-240 672C230 574 566 925 1110 810S1640 556 2200 667" opacity=".8"/>
      <path d="M-240 730C260 586 574 948 1125 835S1680 605 2200 706" opacity=".56"/>
      <path d="M-240 780C296 602 570 965 1150 852S1710 674 2200 762" stroke-width="1.6"/>
      <path d="M-240 866C280 666 590 1005 1170 897S1720 733 2200 820" opacity=".46"/>
      <path d="M-240 972C360 718 615 1085 1200 956S1760 797 2200 870" opacity=".35"/>
    </g>
  </g>
  <path d="M55 114V55h59m1692 0h59v59m0 852v59h-59m-1692 0H55v-59"
        fill="none" stroke="{ring}" stroke-width="2" opacity=".38"/>
</svg>
"""


def khaki_map(mode, animated=False):
    """Lay out the existing Khaki Field contour tile as a full map sheet."""
    paint = {
        key: escape(mode[key], quote=True)
        for key in ("ji-surface", "ji-bg", "ji-st-grid", "ji-st-contour", "ji-st-haz")
    }
    tile = re.search(
        r"url\('data:image/svg\+xml,([^']+)'\)", mode["lovelace-background"]
    )
    contours = ElementTree.fromstring(unquote(tile.group(1)))
    paths = "\n      ".join(
        f'<path d="{escape(path.attrib["d"], quote=True)}" stroke-width="{path.attrib["stroke-width"]}"/>'
        for path in contours.findall("{http://www.w3.org/2000/svg}path")
    )
    motion = ""
    if animated:
        motion = f"""
  <style>
    .bearing {{ animation: settle 7s ease-in-out infinite; }}
    .fix {{ animation: mark 7s ease-in-out infinite; }}
    @keyframes settle {{
      0% {{ transform: rotate(var(--angle)); opacity: 0; }}
      16% {{ opacity: .66; }}
      48%, 84% {{ transform: rotate(0); opacity: .66; }}
      100% {{ transform: rotate(0); opacity: 0; }}
    }}
    @keyframes mark {{
      0%, 42%, 100% {{ opacity: 0; }}
      55%, 83% {{ opacity: .85; }}
    }}
    @media (prefers-reduced-motion: reduce) {{ .bearing, .fix {{ animation: none; display: none; }} }}
  </style>
  <g fill="none" stroke="{paint["ji-st-haz"]}" stroke-width="1.5" stroke-dasharray="7 7">
    <path class="bearing" d="M170 800 1060 735" style="--angle:-15deg;transform-origin:170px 800px"/>
    <path class="bearing" d="M1740 626 1060 735" style="--angle:16deg;transform-origin:1740px 626px"/>
    <path class="bearing" d="M660 1010 1060 735" style="--angle:18deg;transform-origin:660px 1010px"/>
  </g>
  <g class="fix" fill="none" stroke="{paint["ji-st-haz"]}" stroke-width="1.5">
    <circle cx="1060" cy="735" r="13"/>
    <path d="M1041 735h10m18 0h10m-19-19v10m0 18v10"/>
  </g>"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
  <title>JI Khaki Field contour map</title>
  <defs>
    <linearGradient id="paper" x2="1" y2="1">
      <stop stop-color="{paint["ji-surface"]}"/>
      <stop offset="1" stop-color="{paint["ji-bg"]}"/>
    </linearGradient>
    <pattern id="grid" width="96" height="96" patternUnits="userSpaceOnUse">
      <path d="M.5 96V.5H96" fill="none" stroke="{paint["ji-st-grid"]}"/>
    </pattern>
    <g id="contours" fill="none" stroke="{paint["ji-st-contour"]}">
      {paths}
    </g>
  </defs>
  <rect width="1920" height="1080" fill="url(#paper)"/>
  <use href="#contours" transform="translate(-242 186) rotate(-13 280 280) scale(1.9)"/>
  <use href="#contours" transform="translate(1280 28) rotate(23 280 280) scale(1.48)"/>
  <use href="#contours" transform="translate(1090 640) rotate(-16 280 280) scale(1.27)"/>
  <rect width="1920" height="1080" fill="url(#grid)"/>
  <g fill="none" stroke="{paint["ji-st-contour"]}" stroke-width="1.6">
    <path d="M72 106V72h34m1708 0h34v34m0 868v34h-34m-1708 0H72v-34"/>
    <path d="M154 800h32m-16-16v32m1554-190h32m-16-16v32m-1096 368h32m-16-16v32"/>
  </g>{motion}
</svg>
"""


def make_catalog(themes):
    """Keep the original design roles and describe the available backgrounds."""
    result = {}
    for name, theme in themes.items():
        modes = theme["modes"]
        defaults = {
            mode: values.get("lovelace-background", values["primary-background-color"])
            for mode, values in modes.items()
        }
        colors = {
            mode: {
                k: v
                for k, v in values.items()
                if k.startswith("ji-") and k != "ji-baltic-photo"
            }
            for mode, values in modes.items()
        }
        baltic = name == "JI Baltic"
        backgrounds = {"lines" if baltic else "default": {"css": defaults}}
        if baltic:
            backgrounds["lines"]["waves"] = True
            backgrounds["sea"] = {
                "images": {"light": "sea-light.webp", "dark": "sea-dark.webp"}
            }
        if name == "JI Instrument":
            backgrounds["default"].update(
                images={mode: f"instrument-grid-{mode}.svg" for mode in modes},
                motionImages={
                    mode: f"instrument-grid-motion-{mode}.svg" for mode in modes
                },
                motionKey="ji-style-instrument-motion",
                motionLabel={
                    "en": "Animate the measurement grid",
                    "pl": "Animacja siatki pomiarowej",
                },
                label={"en": "Measurement grid", "pl": "Siatka pomiarowa"},
            )
            backgrounds["workbench"] = {
                "images": {mode: f"instrument-workbench-{mode}.webp" for mode in modes},
                "label": {"en": "Workbench", "pl": "Stół pomiarowy"},
                "position": "72% center",
            }
        if name == "JI Liquid HUD":
            backgrounds["default"].update(
                images={mode: f"liquid-hud-waves-{mode}.svg" for mode in modes},
                motionImages={
                    mode: f"liquid-hud-waves-motion-{mode}.svg" for mode in modes
                },
                motionKey="ji-style-liquid-hud-motion",
                motionLabel={"en": "Animate the waves", "pl": "Animacja fal"},
                label={"en": "HUD waves", "pl": "Fale HUD"},
            )
            backgrounds["glass"] = {
                "images": {mode: f"liquid-hud-glass-{mode}.webp" for mode in modes},
                "label": {"en": "Liquid glass", "pl": "Płynne szkło"},
                "position": "60% center",
            }
        if name == "JI Khaki Field":
            backgrounds["default"].update(
                images={mode: f"khaki-field-map-{mode}.svg" for mode in modes},
                motionImages={
                    mode: f"khaki-field-map-motion-{mode}.svg" for mode in modes
                },
                motionKey="ji-style-khaki-field-motion",
                motionLabel={"en": "Animate the bearings", "pl": "Animacja pelengów"},
                label={"en": "Contour map", "pl": "Mapa warstwicowa"},
            )
            backgrounds["terrain"] = {
                "images": {mode: f"khaki-field-terrain-{mode}.webp" for mode in modes},
                "label": {"en": "Aerial terrain", "pl": "Teren z lotu ptaka"},
                "position": "68% center",
            }
        if name in PHOTO_BACKGROUNDS:
            slug, english, polish = PHOTO_BACKGROUNDS[name]
            backgrounds = {
                "photo": {
                    "images": {mode: f"{slug}-photo-{mode}.webp" for mode in modes},
                    "label": {"en": english, "pl": polish},
                    "position": "60% center",
                }
            }
        result[name] = {
            "backgrounds": backgrounds,
            "colors": colors,
            "cardCss": theme["card-mod-card"],
            "cardRadius": theme["ha-card-border-radius"],
            "buttonRadius": theme.get(
                "ha-button-border-radius", theme["button-card-border-radius"]
            ),
            "font": theme["ji-font-sans"],
            "heading": theme.get("ji-font-heading", theme["ji-font-sans"]),
        }
    if "JI Baltic" not in result:
        raise ValueError("The JI Baltic theme is required for the default appearance")
    return result


def main():
    """Update the generated catalog and photography."""
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("theme_pack", type=Path, nargs="?", default=root)
    args = parser.parse_args()
    integration = root / "custom_components" / "ji_style"
    output = integration / "frontend"
    # The integration installs the same theme file that the theme category ships.
    (integration / "themes").mkdir(exist_ok=True)
    shutil.copyfile(
        args.theme_pack / "themes" / "ji-engineering.yaml",
        integration / "themes" / "ji-engineering.yaml",
    )
    for photo in sorted((args.theme_pack / "assets" / "photos").glob("*-photo-*.webp")):
        shutil.copyfile(photo, output / photo.name)
    themes = yaml.safe_load(
        (args.theme_pack / "themes" / "ji-engineering.yaml").read_text(encoding="utf-8")
    )
    catalog = make_catalog(themes)
    (output / "catalog.json").write_text(
        json.dumps(catalog, indent=2) + "\n", encoding="utf-8"
    )
    for mode in ("light", "dark"):
        instrument = themes["JI Instrument"]["modes"][mode]
        (output / f"instrument-grid-{mode}.svg").write_text(
            instrument_grid(instrument), encoding="utf-8"
        )
        (output / f"instrument-grid-motion-{mode}.svg").write_text(
            instrument_grid(instrument, animated=True), encoding="utf-8"
        )
        liquid = themes["JI Liquid HUD"]["modes"][mode]
        (output / f"liquid-hud-waves-{mode}.svg").write_text(
            liquid_waves(liquid), encoding="utf-8"
        )
        (output / f"liquid-hud-waves-motion-{mode}.svg").write_text(
            liquid_waves(liquid, animated=True), encoding="utf-8"
        )
        khaki = themes["JI Khaki Field"]["modes"][mode]
        (output / f"khaki-field-map-{mode}.svg").write_text(
            khaki_map(khaki), encoding="utf-8"
        )
        (output / f"khaki-field-map-motion-{mode}.svg").write_text(
            khaki_map(khaki, animated=True), encoding="utf-8"
        )
        filename = f"sea-{mode}.webp"
        shutil.copyfile(
            args.theme_pack / "assets" / "baltic" / filename, output / filename
        )
    print(f"Bundled {len(catalog)} themes")


if __name__ == "__main__":
    main()
