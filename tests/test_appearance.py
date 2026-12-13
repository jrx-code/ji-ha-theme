"""Protect saved choices when changing themes or restarting Home Assistant."""

import sys
from importlib import import_module
from pathlib import Path
from types import ModuleType

import pytest

package = ModuleType("ji_style_state_test")
package.__path__ = [
    str(Path(__file__).resolve().parents[1] / "custom_components" / "ji_style")
]
sys.modules[package.__name__] = package
Appearance = import_module("ji_style_state_test.appearance").Appearance
CATALOG = {
    "JI Baltic": {"backgrounds": {"lines": {}, "sea": {}}},
    "JI Instrument": {"backgrounds": {"default": {}}},
}


def test_background_is_restored_when_switching_to_previous_theme():
    before = Appearance().choose("background", "sea", CATALOG)
    instrument = before.choose("theme", "JI Instrument", CATALOG)
    assert instrument.option("background", CATALOG) == "default"
    assert instrument.options("background", CATALOG) == ["default"]
    assert (
        instrument.choose("theme", "JI Baltic", CATALOG).option("background", CATALOG)
        == "sea"
    )


def test_reloading_validates_restored_values_against_catalog():
    appearance = Appearance.from_storage(
        {
            "theme": "removed",
            "appearance": "invalid",
            "backgrounds": {"JI Baltic": "removed"},
        },
        CATALOG,
    )
    assert appearance == Appearance()


def test_mode_and_background_persist_independently():
    before = (
        Appearance()
        .choose("appearance", "dark", CATALOG)
        .choose("background", "sea", CATALOG)
    )
    assert Appearance.from_storage(before.storage_data(), CATALOG) == before


def test_rejects_background_not_supported_by_active_theme():
    instrument = Appearance().choose("theme", "JI Instrument", CATALOG)
    with pytest.raises(ValueError):
        instrument.choose("background", "sea", CATALOG)


def test_theme_sync_applies_each_new_theme_once():
    import asyncio
    from types import SimpleNamespace

    ThemeSync = import_module("ji_style_state_test.appearance").ThemeSync
    manager = SimpleNamespace(state=Appearance())
    applied = []

    async def apply(theme, mode):
        applied.append((theme, mode))

    sync = ThemeSync(manager, apply)

    async def run():
        await sync.async_sync()
        await sync.async_sync()
        manager.state = manager.state.choose("background", "sea", CATALOG)
        await sync.async_sync()
        manager.state = manager.state.choose("theme", "JI Instrument", CATALOG)
        await sync.async_sync()

    asyncio.run(run())
    assert applied == [("JI Baltic", "auto"), ("JI Instrument", "auto")]


def test_theme_sync_applies_a_mode_change():
    import asyncio
    from types import SimpleNamespace

    ThemeSync = import_module("ji_style_state_test.appearance").ThemeSync
    manager = SimpleNamespace(state=Appearance())
    applied = []

    async def apply(theme, mode):
        applied.append((theme, mode))

    sync = ThemeSync(manager, apply)

    async def run():
        await sync.async_sync()
        manager.state = manager.state.choose("appearance", "dark", CATALOG)
        await sync.async_sync()

    asyncio.run(run())
    assert applied == [("JI Baltic", "auto"), ("JI Baltic", "dark")]


def test_profile_preference_follows_the_choice_and_keeps_other_keys():
    module = import_module("ji_style_state_test.appearance")
    current = {"theme": "Other", "dark": True, "primaryColor": "#123456"}
    assert module.profile_theme(current, "JI Baltic", "light") == {
        "theme": "JI Baltic", "dark": False, "primaryColor": "#123456"}
    assert module.profile_theme(current, "JI Baltic", "auto") == {
        "theme": "JI Baltic", "primaryColor": "#123456"}
    assert module.profile_theme(None, "JI Instrument", "dark") == {
        "theme": "JI Instrument", "dark": True}
    assert current["theme"] == "Other"


def test_profile_choice_reads_only_ji_themes():
    choice = import_module("ji_style_state_test.appearance").profile_choice
    assert choice({"theme": "JI Baltic"}, CATALOG) == ("JI Baltic", "auto")
    assert choice({"theme": "JI Baltic", "dark": False}, CATALOG) == ("JI Baltic", "light")
    assert choice({"theme": "JI Instrument", "dark": True}, CATALOG) == ("JI Instrument", "dark")
    assert choice({"theme": "3ative_blue"}, CATALOG) is None
    assert choice(None, CATALOG) is None
