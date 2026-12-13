#!/usr/bin/env python3
"""Vendor the five JI body and heading families with their OFL licenses."""

import re
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

FAMILIES = {
    "IBM Plex Sans Condensed:wght@400;600;700": "ibmplexsanscondensed",
    "IBM Plex Serif:wght@600": "ibmplexserif",
    "Manrope:wght@400..800": "manrope",
    "Saira Stencil One": "sairastencilone",
    "Space Grotesk:wght@400..700": "spacegrotesk",
}
AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
)
ROOT = (
    Path(__file__).resolve().parents[1] / "custom_components" / "ji_style" / "frontend"
)


def fetch(url):
    with urlopen(Request(url, headers={"User-Agent": AGENT}), timeout=20) as response:
        return response.read()


def main():
    """Retrieve WOFF2 Latin and Latin Extended subsets."""
    font_dir = ROOT / "fonts"
    font_dir.mkdir(exist_ok=True)
    links = urlencode(
        [("family", family) for family in FAMILIES] + [("display", "swap")]
    )
    css = fetch("https://fonts.googleapis.com/css2?" + links).decode()
    faces = re.findall(r"/\* (?:latin|latin-ext) \*/\s*(@font-face\s*\{[^}]+\})", css)
    if not faces:
        raise ValueError("Google Fonts did not send any Latin faces")
    assets = {}

    def local_font(match):
        url = match.group(1)
        filename = sha256(url.encode()).hexdigest()[:16] + ".woff2"
        assets[filename] = url
        return f"url('fonts/{filename}')"

    local_css = [
        re.sub(r"url\((https://fonts\.gstatic\.com/[^)]+\.woff2)\)", local_font, face)
        for face in faces
    ]
    for slug in FAMILIES.values():
        assets[f"{slug}-OFL.txt"] = (
            f"https://raw.githubusercontent.com/google/fonts/main/ofl/{slug}/OFL.txt"
        )
    with ThreadPoolExecutor(max_workers=5) as executor:
        for name, content in zip(
            assets, executor.map(fetch, assets.values()), strict=True
        ):
            if name.endswith("-OFL.txt"):
                content = (
                    b"\n".join(line.rstrip() for line in content.splitlines()) + b"\n"
                )
            (font_dir / name).write_bytes(content)
    (ROOT / "fonts.css").write_text("\n\n".join(local_css) + "\n", encoding="utf-8")
    print(f"Bundled {len(faces)} font declarations and {len(assets)} files")


if __name__ == "__main__":
    main()
