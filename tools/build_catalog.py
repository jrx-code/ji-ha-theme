"""Verify the shipped JI Design release without a source checkout."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify(root=ROOT):
    files = json.loads((root / "design-lock.json").read_text())
    front = Path("custom_components/ji_style/frontend")
    pack = Path("themes/ji-engineering.yaml")
    required = {str(pack), str(front.parent/pack), str(front/"catalog.json")}
    if not required.issubset(files) or files[str(pack)] != files[str(front.parent/pack)]:
        raise ValueError("Invalid JI release manifest")
    integration = False
    if (root / ("themes" if integration else "custom_components")).exists():
        raise ValueError("Mixed HACS categories")
    for path, digest in files.items():
        if path.startswith("custom_components/") != integration:
            continue
        file = (root/path).resolve()
        if not file.is_relative_to(root) or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f"JI release drift in {path}")


if __name__ == "__main__":
    verify()
