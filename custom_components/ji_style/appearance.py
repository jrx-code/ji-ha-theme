"""Manage the shared appearance and per-theme background selection."""

from asyncio import Lock
from dataclasses import dataclass, field

from .const import APPEARANCE, DEFAULT_THEME, MODES, THEME


@dataclass(frozen=True)
class Appearance:
    """Persist the active theme, mode and the background choices."""

    theme: str = DEFAULT_THEME
    mode: str = "auto"
    backgrounds: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_storage(cls, data, catalog):
        """Validate saved choices against the current catalog."""
        theme = data.get(THEME)
        mode = data.get(APPEARANCE)
        backgrounds = data.get("backgrounds", {})
        if not isinstance(backgrounds, dict):
            backgrounds = {}
        return cls(
            theme=theme if theme in catalog else DEFAULT_THEME,
            mode=mode if mode in MODES else "auto",
            backgrounds={
                key: value
                for key, value in backgrounds.items()
                if key in catalog and value in catalog[key]["backgrounds"]
            },
        )

    def option(self, kind, catalog):
        """Return the active value of a selector."""
        if kind == THEME:
            return self.theme
        if kind == APPEARANCE:
            return self.mode
        defaults = catalog[self.theme]["backgrounds"]
        return self.backgrounds.get(self.theme, next(iter(defaults)))

    def options(self, kind, catalog):
        """Return the currently available options."""
        if kind == THEME:
            return list(catalog)
        if kind == APPEARANCE:
            return list(MODES)
        return list(catalog[self.theme]["backgrounds"])

    def choose(self, kind, option, catalog):
        """Return a new consistent state after applying a selection."""
        if option not in self.options(kind, catalog):
            raise ValueError(f"{option!r} is not available for {kind}")
        if kind == THEME:
            return Appearance(option, self.mode, self.backgrounds)
        if kind == APPEARANCE:
            return Appearance(self.theme, option, self.backgrounds)
        return Appearance(
            self.theme, self.mode, self.backgrounds | {self.theme: option}
        )

    def storage_data(self):
        """Return a JSON-compatible record."""
        return {
            THEME: self.theme,
            APPEARANCE: self.mode,
            "backgrounds": self.backgrounds,
        }


class AppearanceManager:
    """Serialize changes and publish them after saving."""

    def __init__(self, store, catalog):
        self.store = store
        self.catalog = catalog
        self.state = Appearance()
        self.listeners = set()
        self.lock = Lock()

    async def async_load(self):
        """Restore the configured appearance."""
        self.state = Appearance.from_storage(
            await self.store.async_load() or {}, self.catalog
        )

    def subscribe(self, callback):
        """Listen for committed changes."""
        self.listeners.add(callback)
        return lambda: self.listeners.discard(callback)

    async def async_choose(self, kind, option):
        """Save the complete appearance and then update each selector."""
        async with self.lock:
            updated = self.state.choose(kind, option, self.catalog)
            if updated != self.state:
                await self.store.async_save(updated.storage_data())
                self.state = updated
                for listener in tuple(self.listeners):
                    listener()



def profile_theme(current, theme, mode):
    """Return a user's saved theme preference switched to the JI Style choice."""
    value = dict(current) if isinstance(current, dict) else {}
    value["theme"] = theme
    if mode == "auto":
        value.pop("dark", None)
    else:
        value["dark"] = mode == "dark"
    return value


def profile_choice(value, catalog):
    """Return (theme, mode) from a saved preference, or None if it is not a JI theme."""
    if not isinstance(value, dict) or value.get("theme") not in catalog:
        return None
    dark = value.get("dark")
    mode = "auto" if dark is None else "dark" if dark else "light"
    return value["theme"], mode


class ThemeSync:
    """Push the chosen theme and mode to Home Assistant when they change."""

    def __init__(self, manager, apply):
        self.manager = manager
        self.apply = apply
        self.applied = None

    def pending(self):
        """Return (theme, mode) to apply, or None when it was already applied."""
        wanted = (self.manager.state.theme, self.manager.state.mode)
        if wanted == self.applied:
            return None
        self.applied = wanted
        return wanted

    async def async_sync(self):
        """Apply the active theme and mode if they changed since the last call."""
        wanted = self.pending()
        if wanted is not None:
            await self.apply(*wanted)
