"""Create one JI Engineering Style entry from the integrations UI."""

from homeassistant import config_entries

from .const import DOMAIN


class JiStyleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Add the sidebar panel and appearance entities."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Confirm the installation."""
        if self._async_current_entries():
            return self.async_abort(reason="already_configured")
        if user_input is not None:
            return self.async_create_entry(title="JI Engineering Style", data={})
        return self.async_show_form(step_id="user")
