"""Vygeneruje assets/icon.ico a assets/icon.png z loga Rádia9 (číslica „9“).

Spustenie: python tools/make_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def nine_glyph(logo: Image.Image) -> Image.Image:
    """Vyreže poslednú číslicu „9“ (úplne vpravo) z loga."""
    alpha = logo.getchannel("A")
    w, h = logo.size
    ink = [alpha.crop((x, 0, x + 1, h)).getbbox() is not None for x in range(w)]
    right = max(x for x in range(w) if ink[x])
    left = right
    while left > 0 and ink[left - 1]:
        left -= 1
    glyph = logo.crop((left, 0, right + 1, h))
    return glyph.crop(glyph.getbbox())


def main() -> None:
    logo = Image.open(ASSETS / "logo-biele.png").convert("RGBA")
    nine = nine_glyph(logo)

    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=52, fill=(17, 17, 17, 255))
    target_h = int(size * 0.62)
    scale = target_h / nine.height
    g = nine.resize((max(1, int(nine.width * scale)), target_h), Image.LANCZOS)
    img.alpha_composite(g, ((size - g.width) // 2, (size - g.height) // 2))

    img.save(ASSETS / "icon.png")
    img.save(ASSETS / "icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("OK:", ASSETS / "icon.ico")


if __name__ == "__main__":
    main()
