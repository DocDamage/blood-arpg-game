"""Generate crisp 128x64 (2x 64x64 frames: idle + hit recoil) gothic pixel-art
Sanctuary Training Dummy sprite + tangent-space normal map + emissive map,
locked to SpriteKiln's dark gothic palette.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "levels" / "training_dummy.png"
OUT_N = ROOT / "assets" / "levels" / "training_dummy_normal.png"
OUT_E = ROOT / "assets" / "levels" / "training_dummy_emissive.png"

OUTLINE = (15, 11, 23, 255)
WOOD_DK = (68, 44, 28, 255)
WOOD_MD = (104, 70, 44, 255)
WOOD_LT = (146, 102, 66, 255)
STRAW_DK = (150, 122, 72, 255)
STRAW_LT = (210, 184, 124, 255)
IRON_DK = (62, 70, 86, 255)
IRON_LT = (156, 170, 190, 255)
CRIMSON_DK = (107, 13, 28, 255)
CRIMSON_LT = (182, 42, 54, 255)
GOLD_LT = (232, 192, 78, 255)
RUNE_GLOW = (255, 200, 96, 255)


def draw_dummy(im: Image.Image, im_n: Image.Image, im_e: Image.Image, ox: int, tilt: int) -> None:
    d = ImageDraw.Draw(im)
    dn = ImageDraw.Draw(im_n)
    de = ImageDraw.Draw(im_e)

    # Base wooden stand & stone plinth (anchored around foot y = 52)
    d.ellipse([ox + 18, 46, ox + 46, 56], fill=IRON_DK, outline=OUTLINE)
    d.rectangle([ox + 28, 36, ox + 36, 51], fill=WOOD_MD, outline=OUTLINE)
    d.line([(ox + 30, 38), (ox + 30, 50)], fill=WOOD_LT, width=2)

    # Upper post + crossbar (shifts right by tilt on hit frame)
    tx = ox + tilt
    d.rectangle([tx + 28, 18, tx + 36, 40], fill=WOOD_DK, outline=OUTLINE)
    d.rectangle([tx + 12, 24, tx + 52, 31], fill=WOOD_MD, outline=OUTLINE)
    d.line([(tx + 14, 25), (tx + 50, 25)], fill=WOOD_LT, width=1)
    # Iron end caps on crossbar
    d.rectangle([tx + 11, 23, tx + 15, 32], fill=IRON_DK, outline=OUTLINE)
    d.rectangle([tx + 49, 23, tx + 53, 32], fill=IRON_DK, outline=OUTLINE)

    # Straw torso + tattered crimson tabard + iron pauldron
    d.rounded_rectangle([tx + 22, 21, tx + 42, 42], radius=4, fill=STRAW_DK, outline=OUTLINE)
    d.rectangle([tx + 24, 23, tx + 40, 38], fill=CRIMSON_DK, outline=OUTLINE)
    d.polygon([(tx + 25, 24), (tx + 39, 24), (tx + 37, 42), (tx + 32, 38), (tx + 27, 42)], fill=CRIMSON_LT, outline=OUTLINE)
    # Gold rune emblem on chest
    d.polygon([(tx + 32, 26), (tx + 36, 32), (tx + 32, 37), (tx + 28, 32)], fill=GOLD_LT, outline=OUTLINE)
    de.polygon([(tx + 32, 26), (tx + 36, 32), (tx + 32, 37), (tx + 28, 32)], fill=RUNE_GLOW)
    # Iron shoulder pauldrons
    d.pieslice([tx + 17, 20, tx + 29, 32], 180, 360, fill=IRON_LT, outline=OUTLINE)
    d.pieslice([tx + 35, 20, tx + 47, 32], 180, 360, fill=IRON_LT, outline=OUTLINE)

    # Sack head + iron training helm visor
    d.ellipse([tx + 23, 7, tx + 41, 24], fill=STRAW_LT, outline=OUTLINE)
    d.pieslice([tx + 23, 6, tx + 41, 21], 180, 360, fill=IRON_DK, outline=OUTLINE)
    d.line([(tx + 25, 13), (tx + 39, 13)], fill=IRON_LT, width=1)
    # Stitched X-eyes
    d.line([(tx + 27, 16), (tx + 30, 19)], fill=OUTLINE, width=1)
    d.line([(tx + 30, 16), (tx + 27, 19)], fill=OUTLINE, width=1)
    d.line([(tx + 34, 16), (tx + 37, 19)], fill=OUTLINE, width=1)
    d.line([(tx + 37, 16), (tx + 34, 19)], fill=OUTLINE, width=1)

    # Generate clean cylindrical/spherical tangent-space normals wherever alpha > 0
    pix = im.load()
    npix = im_n.load()
    cx = tx + 32.0
    cy = 24.0
    for y in range(64):
        for x in range(ox, ox + 64):
            if pix[x, y][3] > 0:
                nx = max(-0.85, min(0.85, (x - cx) / 18.0))
                ny = max(-0.85, min(0.85, (cy - y) / 26.0))
                nz = max(0.25, (max(0.01, 1.0 - nx * nx - ny * ny)) ** 0.5)
                r = int((nx * 0.5 + 0.5) * 255)
                g = int((ny * 0.5 + 0.5) * 255)
                b = int((nz * 0.5 + 0.5) * 255)
                npix[x, y] = (r, g, b, 255)


def main() -> None:
    im = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    im_n = Image.new("RGBA", (128, 64), (128, 128, 255, 0))
    im_e = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    draw_dummy(im, im_n, im_e, 0, 0)
    draw_dummy(im, im_n, im_e, 64, 4)
    im.save(OUT)
    im_n.save(OUT_N)
    im_e.save(OUT_E)
    print(f"Generated Training Dummy sprite + normal + emissive -> {OUT}")


if __name__ == "__main__":
    main()
