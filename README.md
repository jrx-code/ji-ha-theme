# JI Engineering Style — Home Assistant theme pack

The JI Engineering Style design system, as a set of Home Assistant frontend
themes. One package, ten themes,
each carrying **light + dark** modes that follow Home Assistant's own dark-mode
setting. Colours, tight radii and the Manrope/JetBrains type pair come straight
from the design system's single source of truth (`web/ji.css` + `themes/*.css`);
the theme YAML is generated from it, not hand-tuned.

![JI Baltic — light](docs/baltic-light.png)

The repository also holds the **JI Style panel**, a small integration that
installs these themes itself and adds a sidebar panel to pick the theme, its
background (photos and vector backgrounds) and light or dark mode in one place.

## What you get

- **10 themes** including Baltic, which combines the sea and amber palette
  with the Baltic Ops style.
- **Light + dark** per theme, auto-following the frontend dark-mode setting.
- **Tight JI radii** in the palette themes — 8px cards, 5px controls (styles bring their own) (not the generic 12–24px look).
- The **channel-tick signature** — the 3px accent bar on the leading edge of
  every card, the mark that makes an interface recognisably JI.
- **Manrope / JetBrains Mono** across the UI, with system fallbacks.

Two parts degrade silently if their dependency is absent, so the theme always
works: without the font module the type falls back to the system sans/mono;
without card-mod the channel-tick simply does not draw. Colours and radii need
neither.

JI Engineering cards also carry a finish that needs neither: a solid
`ha-card-background` with an inset `ha-card-box-shadow` that lights the top of
the card. The values are set in `CARD_FINISH` in `tools/gen_ha_theme.py` and
mirrored as `ji-card-surface` and `ji-card-shadow` for the JI Style panel. A
gradient cannot go into `ha-card-background`, because the calendar panel and the
automation trace graph read it as `background-color`.

## Themes

| Theme (HA name) | Primary (light / dark) | Accent | Źródło |
|---|---|---|---|
| JI Engineering | `#1557C0` / `#5FB3F0` | azure `#189CE4` | `ji-design-system/web/ji.css` |
| JI Baltic | `#12647E` / `#5BB8D4` | amber `#C77D27` / `#E8A23D` | `themes/baltic.css` + `styles/baltic-ops.css` |
| JI Forest | `#245C3A` / `#6BC489` | copper `#B5712E` | `ji-design-system/themes/forest.css` |
| JI Graphite | `#2B2F36` / `#C3C9D1` | cyan `#17A2B8` | `ji-design-system/themes/graphite.css` |
| JI Copper | `#394450` / `#AEB9C6` | copper `#C2703D` | `ji-design-system/themes/copper.css` |
| JI Nord | `#5E81AC` / `#88C0D0` | frost `#88C0D0` | `ji-design-system/themes/nord.css` |
| JI Terminal | `#1E7A42` / `#3BD16F` | green `#2FB85F` | `ji-design-system/themes/terminal.css` |

### Styles

A style is more than a palette: it also sets the faces, the radii, the dashboard
background (`lovelace-background`) and the card look (card-mod). Source:
`ji-design-system/styles/<slug>.css`.

| Theme | Faces | Background | Cards (card-mod) |
|---|---|---|---|
| JI Baltic | IBM Plex Serif headings, Manrope | teal aurora + wave lines | sea glass: radius 18, wave along the bottom edge, glass tile icons, pill buttons |
| JI Khaki Field | Saira Stencil One, IBM Plex Sans Condensed | khaki paper, contour lines, km grid | hard double frame, hazard tape slides in on hover |
| JI Liquid HUD | Space Grotesk headings, Manrope | radial blue field, waves | glass with HUD corner brackets, radius 20 |
| JI Instrument | Space Grotesk, Space Mono | millimetre grid | screws, edge VU scale, needle swings up on hover |

The YAML themes render their dashboard backgrounds as static CSS. JI Baltic also
supports the optional waves card below.

Without card-mod, JI Baltic still sets its sea-glass shape through theme variables:
18 px translucent cards with a top highlight, pill buttons, features and badges, round
tile icons and a white switch thumb on a teal track. card-mod adds the blur, the wave
along the bottom edge of each card and the glass shading on tile icons.

Values are the resolved `--ji-*` role tokens from each source file; the YAML is
regenerated from them, so the table and the themes cannot drift apart.

## Install

### Via HACS (theme)

The theme is in the HACS default store.

1. HACS (or the Marketplace on Home Assistant 2026.11+) → search for
   **JI Engineering Style** → download it, then restart Home Assistant (or
   reload themes).
2. `frontend: themes: !include_dir_merge_named themes` must be in your
   `configuration.yaml` (it is in the HA default config).

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=jrx-code&repository=ji-ha-theme&category=theme)

If the search finds nothing yet, add it by hand: HACS → three-dot menu →
**Custom repositories** → `https://github.com/jrx-code/ji-ha-theme`, category
**Theme**.

### Manual

Copy `themes/ji-engineering.yaml` into your `/config/themes/` folder and reload
themes (Developer Tools → YAML → *Reload Themes*, or restart).

### Select the theme

Profile (bottom-left avatar) → **Theme** → pick `JI Baltic` (or any other) and
the light/dark variant. For a dashboard-wide default, call `frontend.set_theme`.

## JI Style panel (integration)

`custom_components/ji_style` is the same product with a control panel on top.
It writes `themes/ji-engineering/ji-engineering.yaml` into your configuration
(the path the theme install uses, so the two never compete), reloads themes,
and adds **JI Style** to the sidebar.

![JI Style panel](docs/panel-baltic-dark.png)

- **Theme** loads one of the 10 designs.
- **Background** lists the choices for that design: a light and a dark photo
  for every palette theme, waves or a sea photo for JI Baltic, a measurement
  grid or a workbench photo for JI Instrument, vector waves or liquid glass for
  JI Liquid HUD, a contour map or aerial terrain for JI Khaki Field. Each theme
  remembers its own background.
- **Appearance** is `auto`, `light` or `dark`; auto follows Home Assistant.

Dashboard views get the chosen background (still images) unless a view sets its
own. Images and fonts ship with the integration, nothing is loaded from outside
your instance, and it sends no telemetry.

The choice is shared: it becomes the default theme (`frontend.set_theme`) and is
written into every user's profile, and picking a JI theme in a profile changes it
for everyone. Three `select` entities (`select.ji_style_theme`,
`select.ji_style_background`, `select.ji_style_appearance`) let automations
change it:

```yaml
action: select.select_option
target:
  entity_id: select.ji_style_theme
data:
  option: JI Baltic
```

Set the theme before selecting a background from its options.

**Install.** Needs Home Assistant 2026.12 or newer. HACS currently lists this
repository as a theme, which installs the theme file only. Until it is listed
as an integration, copy `custom_components/ji_style` into the
`custom_components` folder of your configuration and restart. Then go to
**Settings → Devices & services → Add integration → JI Engineering Style** and
open **JI Style** from the sidebar. `frontend: themes: !include_dir_merge_named
themes` must be in `configuration.yaml`; if it is missing, a repair issue says so.

The catalog, photos and vector backgrounds of the panel are generated from the
theme file: `uv run --no-project --with pyyaml python tools/build_catalog.py`.

## The two optional extras

Both are off until you wire them; the theme is complete without them.

### Fonts — Manrope + JetBrains Mono (and the style faces)

Updating from an earlier version: bump the `?v=` in `extra_module_url` (now `v=2`), or browsers keep the cached module without the style faces.

A Home Assistant theme is a list of CSS variables and cannot register a
`@font-face`, so the faces load from a small module. Copy `ji-font.js` to
`/config/www/ji/ji-font.js` and wire it in:

```yaml
frontend:
  themes: !include_dir_merge_named themes
  extra_module_url:
    - /local/ji/ji-font.js?v=2
```

It loads Manrope and JetBrains Mono, plus the faces of the four styles, from Google Fonts (the browser fetches them,
not the HA host). For a fully offline panel, self-host the `.woff2` and change
the `href` in `ji-font.js`.

### The channel-tick on cards — card-mod

The 3px accent bar on cards is injected through
[lovelace-card-mod](https://github.com/thomasloven/lovelace-card-mod) (HACS),
using this theme's own `card-mod-theme` / `card-mod-card` keys. Install card-mod
and load it as a module:

```yaml
frontend:
  extra_module_url:
    - /hacsfiles/lovelace-card-mod/card-mod.js
    - /local/ji/ji-font.js?v=2
```

On Home Assistant 2026.11+ the Marketplace serves downloads from `/local/community/`, so the
card-mod line can also read `/local/community/lovelace-card-mod/card-mod.js`. The `/hacsfiles/`
path keeps working after the upgrade.

Without card-mod the `card-mod-*` keys are ignored and only the colours, radii
and fonts apply.

### Photo wallpapers

JI Engineering, JI Forest, JI Graphite, JI Copper, JI Nord and JI Terminal set
a photo wallpaper on every dashboard view through `lovelace-background`, with a
light and a dark version. Copy the files from [assets/photos](assets/photos) to
`/config/www/ji/photos/` with their original filenames. Without them the views
keep the plain page colour.

### Baltic waves

Copy `ji-baltic-motion.js` to `/config/www/ji/` and register
`/local/ji/ji-baltic-motion.js` as a JavaScript module in **Settings →
Dashboards → Resources**. Add the card to a view that uses **JI Baltic** and
inherits its theme background.

```yaml
type: custom:ji-baltic-motion
```

Waves start off. The switch saves your choice in the browser, and the card
honours the system's reduced-motion preference. Add `preview: true` to see the
Channel button scheme with interactive samples.

The static Baltic background is also available as [light WebP](assets/baltic/background-light.webp)
and [dark WebP](assets/baltic/background-dark.webp), both at 2560 × 1440.

### Baltic coast photo background

Copy [morning mist](assets/baltic/sea-light.webp) and [blue hour](assets/baltic/sea-dark.webp)
to `/config/www/ji/baltic/` with their original filenames. On a dashboard view
using **JI Baltic**, set this background to follow the current light or dark mode.

```yaml
theme: JI Baltic
background: "var(--ji-baltic-photo) center / cover no-repeat"
```

For the button preview on a photo view, add `motion: false` to the waves card
configuration to hide the wave switch.

### Baltic dashboard controls

Use the waves card on a **JI Baltic** view with the theme's default background.
Create two dropdown helpers with the following options in order.

| Entity | Options |
|---|---|
| `input_select.ji_baltic_background` | `Linie`, `Morze` |
| `input_select.ji_baltic_mode` | `Auto`, `Jasny`, `Ciemny` |

```yaml
type: custom:ji-baltic-motion
background_entity: input_select.ji_baltic_background
mode_entity: input_select.ji_baltic_mode
```

The view follows Home Assistant's effective light or dark mode with `Auto`.
`Jasny` and `Ciemny` override the palette in that dashboard view.
The helpers share their selections between devices and support automations
through `input_select.select_option`. `Fale w tle` remains a browser setting.

## Gallery

| | |
|---|---|
| ![Baltic light](docs/baltic-light.png) | ![Baltic dark](docs/baltic-dark.png) |
| **JI Baltic, light** | **JI Baltic, dark** |
| ![Engineering light](docs/engineering-light.png) | ![Graphite dark](docs/graphite-dark.png) |
| **JI Engineering, light** | **JI Graphite, dark** |
| ![Baltic sea photo dark](docs/baltic-sea-dark.png) | ![Instrument workbench](docs/instrument-workbench-dark.png) |
| **JI Baltic, sea photo, dark** | **JI Instrument, workbench photo** |
| ![Khaki terrain](docs/khaki-terrain-light.png) | ![Nord photo dark](docs/nord-photo-dark.png) |
| **JI Khaki Field, terrain** | **JI Nord, photo, dark** |
| ![Liquid HUD glass](docs/liquid-hud-glass-dark.png) | ![Instrument grid](docs/instrument-dark.png) |
| **JI Liquid HUD, glass** | **JI Instrument, grid** |

<img src="docs/baltic-dark-phone.png" alt="JI Baltic dark on a phone" width="260">

Screenshots from the JI test instance on Home Assistant 2026.12.0 with card-mod
loaded. The photo backgrounds of Instrument, Liquid HUD and Khaki Field come with
the JI Style panel; the other photos also work with the theme file alone.

## Source of truth / regenerating

The YAML is generated from the design system repo
(`the JI design system`). To regenerate after a palette change there:

```
python3 tools/gen_ha_theme.py <path-to-ji-design-system> themes/ji-engineering.yaml
```

Do not hand-edit `themes/ji-engineering.yaml`; change the tokens in the design
system and regenerate, so web, Android and Home Assistant stay one system.

## Licence

MIT — see `LICENSE`.
