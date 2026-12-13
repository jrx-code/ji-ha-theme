"""Install the bundled theme file where Home Assistant loads themes."""

from pathlib import Path

BUNDLED = Path(__file__).parent / "themes" / "ji-engineering.yaml"
# The same place the theme category of HACS puts it, so the two never compete.
TARGET = Path("themes") / "ji-engineering" / "ji-engineering.yaml"


def install_theme(config_dir, source=BUNDLED):
    """Copy the bundled themes into the config directory; return True if it changed."""
    data = Path(source).read_bytes()
    target = Path(config_dir) / TARGET
    if target.is_file() and target.read_bytes() == data:
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".yaml.tmp")
    temporary.write_bytes(data)
    temporary.replace(target)
    return True
