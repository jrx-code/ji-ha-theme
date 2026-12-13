"""The integration installs the same theme file the theme category ships."""

import sys
from importlib import import_module
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
package = ModuleType("ji_style_theme_test")
package.__path__ = [str(ROOT / "custom_components" / "ji_style")]
sys.modules[package.__name__] = package
theme_file = import_module("ji_style_theme_test.theme_file")


def test_bundled_theme_matches_the_theme_pack():
    assert theme_file.BUNDLED.read_bytes() == (ROOT / "themes" / "ji-engineering.yaml").read_bytes()


def test_install_writes_once_and_replaces_an_older_copy(tmp_path):
    assert theme_file.install_theme(tmp_path) is True
    target = tmp_path / "themes" / "ji-engineering" / "ji-engineering.yaml"
    assert target.read_bytes() == theme_file.BUNDLED.read_bytes()
    assert theme_file.install_theme(tmp_path) is False
    target.write_text("old: {}\n", encoding="utf-8")
    assert theme_file.install_theme(tmp_path) is True
    assert target.read_bytes() == theme_file.BUNDLED.read_bytes()
    assert not list(target.parent.glob("*.tmp"))
