"""Render the Holdguard icon set with headless Chrome: a white shield with a check on a blue-to-navy field.

    python3 docs/brand/make_icons.py

Writes the PNGs that app.json points at in assets/images, plus the dApp Store icon in docs/brand.
"""
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FIELD = "background:linear-gradient(135deg,#2563EB 0%,#1E3A8A 55%,#0B1220 100%)"
SHIELD = "M50 6 L86 19 V47 C86 71 70 87 50 95 C30 87 14 71 14 47 V19 Z"
CHECK = "33,50 45,62 68,37"


def svg(size, scale, fill, check, check_width=9):
    pad = (1 - scale) / 2 * 100
    return (f'<svg width="{size}" height="{size}" viewBox="{-pad / scale} {-pad / scale} {100 / scale} {100 / scale}" '
            f'xmlns="http://www.w3.org/2000/svg"><path d="{SHIELD}" fill="{fill}"/>'
            f'<polyline points="{CHECK}" fill="none" stroke="{check}" stroke-width="{check_width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def render(out, size, body, background):
    page = Path(tempfile.mkdtemp()) / "icon.html"
    page.write_text(f'<html><body style="margin:0;width:{size}px;height:{size}px;{background}">{body}</body></html>')
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                    f"--screenshot={out}", f"--window-size={size},{size}", page.as_uri()],
                   check=True, capture_output=True)
    print(out.relative_to(ROOT), size)


def main():
    img = ROOT / "assets" / "images"
    brand = ROOT / "docs" / "brand"
    for path, size in ((img / "icon.png", 1024), (brand / "dapp-store-icon-512.png", 512), (img / "favicon.png", 48)):
        render(path, size, svg(size, 0.62, "#ffffff", "#1E40AF"), FIELD)
    render(img / "android-icon-background.png", 512, "", FIELD)
    # Adaptive foreground: the shield sits inside the central 66% safe zone that every launcher mask keeps.
    render(img / "android-icon-foreground.png", 512, svg(512, 0.42, "#ffffff", "#1E40AF"), "background:transparent")
    render(img / "android-icon-monochrome.png", 432, svg(432, 0.42, "#ffffff", "#000000"), "background:transparent")
    render(img / "splash-icon.png", 228, svg(228, 0.9, "#ffffff", "#1E40AF"), "background:transparent")


if __name__ == "__main__":
    main()
