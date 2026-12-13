"""JI Engineering Style: themes, sidebar panel and bundled frontend."""

import json
from urllib.parse import urlencode
from pathlib import Path

from homeassistant.components.frontend.storage import async_user_store
from homeassistant.components.frontend import (
    DATA_THEMES,
    add_extra_js_url,
    async_remove_panel,
    remove_extra_js_url,
)
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.panel_custom import async_register_panel
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

from .appearance import AppearanceManager, ThemeSync, profile_choice, profile_theme
from .const import DEFAULT_THEME, DOMAIN, FIELDS, PANEL_PATH
from .theme_file import TARGET, install_theme

FRONTEND_DIR = Path(__file__).parent / "frontend"
PLATFORMS = [Platform.SELECT]
STATIC_URL = f"/{DOMAIN}_assets"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _read_catalog():
    return json.loads((FRONTEND_DIR / "catalog.json").read_text(encoding="utf-8"))


def _store(hass, entry):
    return Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")


async def async_setup(hass, config):
    """Serve the integration's own frontend directory."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(FRONTEND_DIR), False)]
    )
    return True


async def _async_install_themes(hass):
    """Put the bundled themes in the config directory and load them."""
    changed = await hass.async_add_executor_job(install_theme, hass.config.config_dir)
    if changed or DEFAULT_THEME not in hass.data.get(DATA_THEMES, {}):
        await hass.services.async_call("frontend", "reload_themes", blocking=True)
    if DEFAULT_THEME in hass.data.get(DATA_THEMES, {}):
        ir.async_delete_issue(hass, DOMAIN, "themes_not_loaded")
        return
    # Home Assistant reads themes only from the folder named in configuration.yaml.
    ir.async_create_issue(
        hass,
        DOMAIN,
        "themes_not_loaded",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="themes_not_loaded",
        translation_placeholders={"path": str(TARGET)},
    )


async def async_setup_entry(hass, entry):
    """Restore preferences, expose entities and register the sidebar panel."""
    await _async_install_themes(hass)
    catalog = await hass.async_add_executor_job(_read_catalog)
    manager = entry.runtime_data = AppearanceManager(_store(hass, entry), catalog)
    await manager.async_load()

    async def user_stores():
        users = await hass.auth.async_get_users()
        return [
            await async_user_store(hass, user.id)
            for user in users
            if user.is_active and not user.system_generated
        ]

    async def apply_appearance(theme, mode):
        # Server default for dashboards, then every saved profile preference, which
        # Home Assistant 2026.12 keeps on the server and pushes to open browsers.
        await hass.services.async_call(
            "frontend", "set_theme", {"name": theme, "name_dark": theme}, blocking=True
        )
        for store in await user_stores():
            current = store.data.get("theme")
            wanted = profile_theme(current, theme, mode)
            if wanted != current:
                await store.async_set_item("theme", wanted)

    sync = ThemeSync(manager, apply_appearance)

    async def adopt(choice):
        theme, mode = choice
        if theme != manager.state.theme:
            await manager.async_choose("theme", theme)
        if mode != manager.state.mode:
            await manager.async_choose("appearance", mode)

    # A JI theme picked in a user profile becomes the JI Style choice for everyone.
    for store in await user_stores():

        @callback
        def profile_changed(store=store):
            choice = profile_choice(store.data.get("theme"), catalog)
            if choice:
                entry.async_create_background_task(hass, adopt(choice), f"{DOMAIN} profile")

        entry.async_on_unload(store.async_subscribe("theme", profile_changed))

    @callback
    def schedule_sync():
        entry.async_create_background_task(hass, sync.async_sync(), f"{DOMAIN} theme")

    entry.async_on_unload(manager.subscribe(schedule_sync))
    schedule_sync()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    registry = er.async_get(hass)
    selectors = {
        kind: registry.async_get_entity_id(Platform.SELECT, DOMAIN, kind)
        for kind in FIELDS
    }
    if not all(selectors.values()):
        await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        raise ConfigEntryError("JI Style appearance entities could not be registered")

    try:
        integration = await async_get_integration(hass, DOMAIN)
        await async_register_panel(
            hass,
            frontend_url_path=PANEL_PATH,
            webcomponent_name="ji-style-panel",
            sidebar_title="JI Style",
            sidebar_icon="mdi:palette-outline",
            module_url=f"{STATIC_URL}/panel.js?v={integration.version}",
            config={"selectors": selectors},
        )
    except Exception:
        await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
        raise

    # Dashboards take the panel's background through a module loaded on every page.
    params = urlencode(
        {"v": integration.version, "theme": selectors["theme"],
         "background": selectors["background"]}
    )
    background_url = f"{STATIC_URL}/background.js?{params}"
    add_extra_js_url(hass, background_url)
    entry.async_on_unload(lambda: remove_extra_js_url(hass, background_url))
    return True


async def async_unload_entry(hass, entry):
    """Unload the entities and remove the sidebar item."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    async_remove_panel(hass, PANEL_PATH)
    return True


async def async_remove_entry(hass, entry):
    """Delete the stored preferences when the entry is removed."""
    await _store(hass, entry).async_remove()
