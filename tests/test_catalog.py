"""Checks on the bundled catalog and the panel stylesheet."""

import json
from pathlib import Path

FRONTEND = Path(__file__).parents[1] / "custom_components" / "ji_style" / "frontend"


def test_engineering_carries_card_finish_in_both_modes():
    catalog = json.loads((FRONTEND / "catalog.json").read_text(encoding="utf-8"))
    for mode in ("light", "dark"):
        colors = catalog["JI Engineering"]["colors"][mode]
        assert colors["ji-card-surface"].startswith("#")
        assert "inset" in colors["ji-card-shadow"]


def test_panel_card_falls_back_when_theme_has_no_finish():
    css = (FRONTEND / "panel.css").read_text(encoding="utf-8")
    assert "var(--ji-card-surface, var(--ji-surface" in css
    assert "box-shadow: var(--ji-card-shadow, none)" in css


def test_every_theme_defines_the_colours_the_panel_uses():
    import re

    catalog = json.loads((FRONTEND / "catalog.json").read_text(encoding="utf-8"))
    css = (FRONTEND / "panel.css").read_text(encoding="utf-8")
    used = set(re.findall(r"var\(--(ji-[a-z-]+)\)", css))
    assert {"ji-primary", "ji-danger-bg", "ji-outline-variant"} <= used
    for name, theme in catalog.items():
        for mode in ("light", "dark"):
            missing = used - theme["colors"][mode].keys()
            assert not missing, f"{name} {mode} lacks {sorted(missing)}"


def test_every_selector_option_has_a_translation():
    catalog = json.loads((FRONTEND / "catalog.json").read_text(encoding="utf-8"))
    backgrounds = {key for theme in catalog.values() for key in theme["backgrounds"]}
    root = FRONTEND.parent
    for name in ("strings.json", "translations/en.json", "translations/pl.json"):
        select = json.loads((root / name).read_text(encoding="utf-8"))["entity"]["select"]
        assert set(select) == {"theme", "background", "appearance"}, name
        assert backgrounds <= select["background"]["state"].keys(), name
        assert set(select["appearance"]["state"]) == {"auto", "light", "dark"}, name
