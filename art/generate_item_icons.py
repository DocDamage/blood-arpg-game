"""Generate crisp 32x32 dark gothic UI item & equipment icons atlas (256x64, 8x2 grid)
locked to SpriteKiln's gothic.yaml palette for the OoT Pause Menu & Quick-Slots.
Grid indices:
  0: Sword/Greatsword   1: Void Staff      2: Halberd/Spear   3: Twin Daggers
  4: Warhammer/Mace     5: Heater Shield   6: Eldritch Helm   7: Gothic Chestplate
  8: Iron Greaves       9: Eldritch Ring  10: Crimson Flask  11: Void Tincture
 12: Ashen Fire Bomb   13: Ash Shard      14: Eldritch Seal  15: Relic Grimoire
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "ui" / "item_icons.png"

OUTLINE = (15, 11, 23, 255)
STEEL_DK = (65, 74, 92, 255)
STEEL_LT = (195, 208, 224, 255)
GOLD_DK = (138, 90, 22, 255)
GOLD_LT = (232, 192, 78, 255)
BLOOD_DK = (107, 13, 28, 255)
BLOOD_LT = (214, 58, 58, 255)
VOID_DK = (76, 36, 128, 255)
VOID_LT = (196, 116, 255, 255)
BONE_DK = (122, 90, 64, 255)
BONE_LT = (210, 185, 138, 255)
FLAME_LT = (255, 166, 61, 255)
BLUE_LT = (96, 184, 255, 255)


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def c(idx: int):
        return (idx % 8) * 32, (idx // 8) * 32

    # 0: Sword
    x, y = c(0)
    d.polygon([(x+25, y+5), (x+27, y+7), (x+12, y+22), (x+10, y+20)], fill=STEEL_LT, outline=OUTLINE)
    d.line([(x+8, y+17), (x+15, y+24)], fill=GOLD_LT, width=3)
    d.line([(x+5, y+27), (x+11, y+21)], fill=BONE_DK, width=3)

    # 1: Void Staff
    x, y = c(1)
    d.line([(x+6, y+27), (x+22, y+11)], fill=BONE_DK, width=3)
    d.ellipse([x+18, y+4, x+28, y+14], fill=VOID_LT, outline=OUTLINE)
    d.ellipse([x+21, y+6, x+25, y+10], fill=(255, 240, 255, 255))

    # 2: Halberd/Spear
    x, y = c(2)
    d.line([(x+5, y+27), (x+24, y+8)], fill=BONE_DK, width=2)
    d.polygon([(x+22, y+4), (x+28, y+5), (x+25, y+14), (x+18, y+10)], fill=STEEL_LT, outline=OUTLINE)

    # 3: Twin Daggers
    x, y = c(3)
    d.polygon([(x+12, y+6), (x+16, y+10), (x+8, y+22), (x+6, y+20)], fill=BLOOD_LT, outline=OUTLINE)
    d.polygon([(x+24, y+8), (x+27, y+12), (x+18, y+24), (x+16, y+22)], fill=STEEL_LT, outline=OUTLINE)

    # 4: Warhammer
    x, y = c(4)
    d.line([(x+6, y+26), (x+20, y+12)], fill=BONE_DK, width=3)
    d.rectangle([x+14, y+5, x+27, y+15], fill=STEEL_DK, outline=OUTLINE)
    d.line([(x+15, y+10), (x+26, y+10)], fill=GOLD_LT, width=2)

    # 5: Shield
    x, y = c(5)
    d.polygon([(x+7, y+5), (x+25, y+5), (x+24, y+19), (x+16, y+28), (x+8, y+19)], fill=STEEL_DK, outline=OUTLINE)
    d.line([(x+16, y+7), (x+16, y+25)], fill=GOLD_LT, width=2)
    d.line([(x+9, y+14), (x+23, y+14)], fill=GOLD_LT, width=2)

    # 6: Helm
    x, y = c(6)
    d.pieslice([x+7, y+6, x+25, y+24], 180, 360, fill=STEEL_LT, outline=OUTLINE)
    d.rectangle([x+7, y+14, x+25, y+26], fill=STEEL_DK, outline=OUTLINE)
    d.rectangle([x+10, y+17, x+22, y+20], fill=OUTLINE)
    d.rectangle([x+14, y+3, x+18, y+10], fill=BLOOD_LT, outline=OUTLINE)

    # 7: Chestplate
    x, y = c(7)
    d.polygon([(x+8, y+6), (x+24, y+6), (x+27, y+13), (x+23, y+26), (x+9, y+26), (x+5, y+13)], fill=STEEL_DK, outline=OUTLINE)
    d.line([(x+16, y+8), (x+16, y+24)], fill=GOLD_LT, width=2)

    # 8: Boots
    x, y = c(8)
    d.rectangle([x+8, y+8, x+16, y+24], fill=STEEL_DK, outline=OUTLINE)
    d.rectangle([x+8, y+20, x+23, y+26], fill=BONE_DK, outline=OUTLINE)

    # 9: Ring
    x, y = c(9)
    d.ellipse([x+7, y+9, x+25, y+27], outline=GOLD_LT, width=4)
    d.ellipse([x+12, y+5, x+20, y+13], fill=BLOOD_LT, outline=OUTLINE)

    # 10: Crimson Health Flask
    x, y = c(10)
    d.rectangle([x+13, y+5, x+19, y+11], fill=BONE_LT, outline=OUTLINE)
    d.ellipse([x+7, y+10, x+25, y+27], fill=BLOOD_LT, outline=OUTLINE)
    d.ellipse([x+11, y+14, x+15, y+18], fill=(255, 190, 190, 255))

    # 11: Void Mana Tincture
    x, y = c(11)
    d.rectangle([x+13, y+5, x+19, y+11], fill=BONE_LT, outline=OUTLINE)
    d.ellipse([x+7, y+10, x+25, y+27], fill=BLUE_LT, outline=OUTLINE)
    d.ellipse([x+11, y+14, x+15, y+18], fill=(220, 245, 255, 255))

    # 12: Ashen Fire Bomb
    x, y = c(12)
    d.ellipse([x+7, y+11, x+25, y+27], fill=(42, 36, 52, 255), outline=OUTLINE)
    d.line([(x+16, y+11), (x+21, y+6)], fill=BONE_LT, width=2)
    d.ellipse([x+19, y+3, x+25, y+9], fill=FLAME_LT)

    # 13: Ash Shard
    x, y = c(13)
    d.polygon([(x+16, y+4), (x+24, y+14), (x+19, y+27), (x+11, y+27), (x+8, y+14)], fill=VOID_LT, outline=OUTLINE)
    d.polygon([(x+16, y+6), (x+21, y+14), (x+16, y+24)], fill=(235, 200, 255, 255))

    # 14: Eldritch Seal
    x, y = c(14)
    d.ellipse([x+5, y+5, x+27, y+27], fill=BLOOD_DK, outline=GOLD_LT, width=2)
    d.polygon([(x+16, y+8), (x+22, y+22), (x+10, y+22)], outline=GOLD_LT)

    # 15: Grimoire
    x, y = c(15)
    d.rectangle([x+7, y+5, x+25, y+27], fill=VOID_DK, outline=OUTLINE)
    d.rectangle([x+9, y+7, x+23, y+25], outline=GOLD_LT)
    d.ellipse([x+13, y+13, x+19, y+19], fill=GOLD_LT)

    im.save(OUT)
    print(f"Generated 16 gothic 32x32 item icons -> {OUT}")


if __name__ == "__main__":
    main()
