import yaml

from tools.build_catalog import ROOT, verify


def test_standalone_theme():
    verify()
    pack = ROOT / "themes" / "ji-engineering.yaml"
    assert list(pack.parent.iterdir()) == [pack]
    themes = yaml.safe_load(pack.read_text())
    assert len(themes) == 15
    for theme in themes.values():
        assert set(theme["modes"]) == {"light", "dark"}
