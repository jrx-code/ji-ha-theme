"""Expose panel preferences as entities for Home Assistant automations."""

from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .const import APPEARANCE, BACKGROUND, DOMAIN, FIELDS, THEME

ICONS = {
    THEME: "mdi:palette",
    BACKGROUND: "mdi:image",
    APPEARANCE: "mdi:theme-light-dark",
}


async def async_setup_entry(hass, entry, async_add_entities):
    """Add the theme, background and appearance selectors."""
    device = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="JI Style",
        manufacturer="JI Engineering",
        entry_type=DeviceEntryType.SERVICE,
    )
    async_add_entities(
        JiStyleSelect(entry.runtime_data, kind, device) for kind in FIELDS
    )


class JiStyleSelect(SelectEntity):
    """Select a property of the JI Style panel."""

    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, manager, kind, device):
        self.manager = manager
        self.kind = kind
        self._attr_unique_id = kind
        # Keep the documented IDs regardless of the translated names.
        self.entity_id = f"select.{DOMAIN}_{kind}"
        self._attr_translation_key = kind
        self._attr_device_info = device
        self._attr_icon = ICONS[kind]

    @property
    def options(self):
        """Return options for the active theme."""
        return self.manager.state.options(self.kind, self.manager.catalog)

    @property
    def current_option(self):
        """Return the active option."""
        return self.manager.state.option(self.kind, self.manager.catalog)

    async def async_added_to_hass(self):
        """Receive committed appearance updates."""
        self.async_on_remove(self.manager.subscribe(self.async_write_ha_state))

    async def async_select_option(self, option):
        """Apply and persist a new preference."""
        try:
            await self.manager.async_choose(self.kind, option)
        except (ValueError, OSError) as exc:
            raise HomeAssistantError(str(exc)) from exc
