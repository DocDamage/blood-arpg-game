"""Rich asset extractor for Ashen Veil:
Pulls multi-variant floor tiles, non-solid floor decals (blood, bones, ritual circles,
cracks), and 32+ architectural/environmental props (trees, blacksmith forge, benches,
fences, barrels, crates, urns, statues, cages/chains, tombstones, wells, lamps, gates,
pillars, spikes) directly from downloads/tile sets/ and compiles 16-mask Wang autotiles
via Pixel Studio's pixel_pipeline.
"""

from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pixel-studio" / "python"))
from pixel_pipeline import world as ps_world  # noqa: E402

TILES_DIR = ROOT / "downloads" / "tile sets"
OUT_DIR = ROOT / "assets" / "levels"
WORK_DIR = ROOT / "art" / "pixel_studio_work" / "downloaded_rich"


def load_png_from_zip(zip_path: Path, member_substr: str = "") -> Image.Image:
    with zipfile.ZipFile(zip_path, "r") as zf:
        pngs = [
            n for n in zf.namelist()
            if n.lower().endswith(".png") and "__macosx" not in n.lower()
        ]
        target = pngs[0]
        if member_substr:
            for n in pngs:
                if member_substr.lower() in n.lower():
                    target = n
                    break
        return Image.open(io.BytesIO(zf.read(target))).convert("RGBA")


def strip_solid_bg(im: Image.Image) -> Image.Image:
    arr = np.array(im)
    alpha = arr[:, :, 3]
    if np.mean(alpha < 20) > 0.12:
        return im
    bg = arr[2, 2, :3].astype(np.int32)
    diff = np.abs(arr[:, :, :3].astype(np.int32) - bg).sum(axis=2)
    arr[diff < 38, 3] = 0
    return Image.fromarray(arr, "RGBA")


def find_sprite_boxes(im: Image.Image, min_y_frac: float = 0.15, min_size: int = 38) -> list[tuple[int, int, int, int]]:
    im = strip_solid_bg(im)
    arr = np.array(im)
    h, w, _ = arr.shape
    y_start = int(h * min_y_frac)
    alpha = arr[y_start:, :, 3] > 24

    row_has = alpha.any(axis=1)
    bands: list[tuple[int, int]] = []
    in_b = False
    b0 = 0
    for y in range(len(row_has)):
        if row_has[y] and not in_b:
            in_b = True
            b0 = y
        elif not row_has[y] and in_b:
            in_b = False
            if y - b0 >= min_size:
                bands.append((y_start + b0, y_start + y))
    if in_b and len(row_has) - b0 >= min_size:
        bands.append((y_start + b0, h))

    boxes: list[tuple[int, int, int, int]] = []
    for by0, by1 in bands:
        sub = arr[by0:by1, :, 3] > 24
        col_has = sub.any(axis=0)
        in_c = False
        c0 = 0
        for x in range(len(col_has)):
            if col_has[x] and not in_c:
                in_c = True
                c0 = x
            elif not col_has[x] and in_c:
                in_c = False
                if x - c0 >= min_size:
                    cell_a = arr[by0:by1, c0:x, 3] > 24
                    ys = np.where(cell_a.any(axis=1))[0]
                    if len(ys) > 0:
                        boxes.append((c0, by0 + int(ys[0]), x, by0 + int(ys[-1]) + 1))
        if in_c and w - c0 >= min_size:
            cell_a = arr[by0:by1, c0:w, 3] > 24
            ys = np.where(cell_a.any(axis=1))[0]
            if len(ys) > 0:
                boxes.append((c0, by0 + int(ys[0]), w, by0 + int(ys[-1]) + 1))
    return boxes


def extract_square_tile(im: Image.Image, box_idx: int = 0, size: int = 32, darken: float = 0.72, inset_frac: float = 0.16) -> Image.Image:
    im = strip_solid_bg(im)
    boxes = find_sprite_boxes(im, min_y_frac=0.15, min_size=42)
    sq = [b for b in boxes if 0.72 <= (b[2] - b[0]) / max(1, (b[3] - b[1])) <= 1.38]
    if sq:
        boxes = sq
    if not boxes:
        w, h = im.size
        s = min(w, h) // 4
        crop = im.crop((w // 2 - s // 2, h // 2 - s // 2, w // 2 + s // 2, h // 2 + s // 2))
    else:
        b = boxes[box_idx % len(boxes)]
        crop = im.crop(b)
    # Inset well past any dark border/outline on catalog tiles so terrain tiles seamlessly without a waffle grid!
    cw, ch = crop.size
    ix = max(4, int(cw * inset_frac))
    iy = max(4, int(ch * inset_frac))
    if cw > ix * 2 + 8 and ch > iy * 2 + 8:
        crop = crop.crop((ix, iy, cw - ix, ch - iy))
    tile = crop.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    arr = np.array(tile)
    opaque = arr[:, :, 3] > 180
    if opaque.any():
        med = np.median(arr[opaque, :3], axis=0).astype(np.uint8)
        trans = arr[:, :, 3] < 220
        arr[trans, 0] = med[0]
        arr[trans, 1] = med[1]
        arr[trans, 2] = med[2]
        arr[:, :, 3] = 255
        tile = Image.fromarray(arr, "RGBA")
    if darken != 1.0:
        tile = ImageEnhance.Brightness(tile).enhance(darken)
    return tile


def extract_prop(im: Image.Image, box_idx: int = 0, size: int = 32, darken: float = 0.90) -> Image.Image:
    im = strip_solid_bg(im)
    boxes = find_sprite_boxes(im, min_y_frac=0.14, min_size=34)
    if not boxes:
        return Image.new("RGBA", (size, size), (0, 0, 0, 0))
    b = boxes[box_idx % len(boxes)]
    crop = im.crop(b).convert("RGBA")
    cw, ch = crop.size
    scale = min((size - 2) / max(1, cw), (size - 2) / max(1, ch))
    nw, nh = max(1, int(cw * scale)), max(1, int(ch * scale))
    resized = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    if darken != 1.0:
        rgb = ImageEnhance.Brightness(resized.convert("RGB")).enhance(darken)
        resized = Image.merge("RGBA", (*rgb.split(), resized.split()[3]))
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    canvas.alpha_composite(resized, ((size - nw) // 2, size - nh))
    return canvas


def build_autotile(name: str, tex_a: Image.Image, tex_b: Image.Image, seed: int) -> Path:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    pa = WORK_DIR / f"{name}_a.png"
    pb = WORK_DIR / f"{name}_b.png"
    tex_a.save(pa)
    tex_b.save(pb)
    sha_a = hashlib.sha256(pa.read_bytes()).hexdigest()
    sha_b = hashlib.sha256(pb.read_bytes()).hexdigest()
    res = ps_world.corner_guides(
        {
            "op": "corner_guides",
            "inputs": [
                {"role": "layer", "ordinal": 0, "relPath": pa.name, "sha256": sha_a},
                {"role": "layer", "ordinal": 1, "relPath": pb.name, "sha256": sha_b},
            ],
            "recipe": {
                "version": 1,
                "cellSize": [32, 32],
                "bandPx": 4,
                "seed": seed,
                "diagonals": {"mask5": "connected", "mask10": "separated"},
            },
        },
        WORK_DIR,
    )
    atlas_out = None
    for out in res.get("outputs", []):
        if out.get("role") == "atlas":
            atlas_out = WORK_DIR / (out.get("relPath") or out.get("path", ""))
            break
    dest = OUT_DIR / f"{name}_autotile.png"
    dest.write_bytes(atlas_out.read_bytes())
    return dest


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    # Load source sheets across all 6 biome packs
    mv_dirt = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "2. Dirt path tiles.zip")
    mv_cobble = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "1. Cobblestone floor tiles.zip")
    mv_trees = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "15. Trees and nature.zip")
    mv_smith = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "18. Blacksmith props.zip")
    mv_lamps = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "13. Lamps and torches.zip")
    mv_square = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "14. Town square decorations.zip")
    mv_fences = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "10. Wooden fences and gates.zip")
    mv_barrels = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "11. Barrels, Crates and sacks.zip")
    mv_benches = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "17. Benches and seating.zip")
    mv_street = load_png_from_zip(TILES_DIR / "Medieval Village Town" / "12. Street Props.zip")

    dg_floor = load_png_from_zip(TILES_DIR / "Dungeon" / "Floor tiles!.zip")
    dg_doors = load_png_from_zip(TILES_DIR / "Dungeon" / "doors and arches.zip")
    dg_pillars = load_png_from_zip(TILES_DIR / "Dungeon" / "Pillars and columns.zip")
    dg_occult = load_png_from_zip(TILES_DIR / "Dungeon" / "Magical and occult.zip")
    dg_furn = load_png_from_zip(TILES_DIR / "Dungeon" / "Furniture and fixtures.zip")
    dg_urns = load_png_from_zip(TILES_DIR / "Dungeon" / "Jars, pots and urns.zip")
    dg_bones = load_png_from_zip(TILES_DIR / "Dungeon" / "skeletons and bones.zip")
    dg_blood = load_png_from_zip(TILES_DIR / "Dungeon" / "BLOOD AND GORE.zip")
    dg_crates = load_png_from_zip(TILES_DIR / "Dungeon" / "Barrels, crates and sacks.zip")

    cf_zip = TILES_DIR / "Creepy Forest Horror Megapack.zip"
    cf_ground = load_png_from_zip(cf_zip, "1. Dead Forest")
    cf_swamp = load_png_from_zip(cf_zip, "2. Mod And Swamp")
    cf_tomb = load_png_from_zip(cf_zip, "11. Tombstones")
    cf_well = load_png_from_zip(cf_zip, "17. Abandoned Wells")
    cf_ritual = load_png_from_zip(cf_zip, "12. Ritual Circles")
    cf_cages = load_png_from_zip(cf_zip, "16. Cages And Chains")
    cf_grave = load_png_from_zip(cf_zip, "10. Graveyard Props")
    cf_lantern = load_png_from_zip(cf_zip, "13. Lanterns And Torches")

    ph_floor = load_png_from_zip(TILES_DIR / "Psychological Horror Dungeon" / "Floor tiles and wall tiles.zip")
    ph_statues = load_png_from_zip(TILES_DIR / "Psychological Horror Dungeon" / "Statues and figures.zip")
    ph_occult = load_png_from_zip(TILES_DIR / "Psychological Horror Dungeon" / "Occult and horror elements.zip")

    vi_floor = load_png_from_zip(TILES_DIR / "Volcanic Inferno Dungeon" / "1. Floor tiles.zip")
    vi_wall = load_png_from_zip(TILES_DIR / "Volcanic Inferno Dungeon" / "2. wall tiles.zip")
    vi_spikes = load_png_from_zip(TILES_DIR / "Volcanic Inferno Dungeon" / "10. Spikes and harzards.zip")
    vi_chains = load_png_from_zip(TILES_DIR / "Volcanic Inferno Dungeon" / "11. Chains and hooks.zip")
    vi_pillars = load_png_from_zip(TILES_DIR / "Volcanic Inferno Dungeon" / "8. Volcanic pillars.zip")

    cg_img = load_png_from_zip(TILES_DIR / "Crimson Gothic Castle" / "Crimson Gothic Castle.zip", "Set 1 (4)")

    # 1. Build 5 Biome Autotiles (128x128 each)
    build_autotile("sanctuary", extract_square_tile(mv_dirt, 0, darken=0.52), extract_square_tile(mv_cobble, 1, darken=0.68), 1337)
    build_autotile("cloister", extract_square_tile(dg_floor, 10, darken=0.58), extract_square_tile(dg_floor, 1, darken=0.78), 4242)
    build_autotile("crypt", extract_square_tile(ph_floor, 0, darken=0.58), extract_square_tile(vi_floor, 1, darken=0.72), 7777)
    build_autotile("marsh", extract_square_tile(cf_swamp, 0, darken=0.60), extract_square_tile(cf_ground, 0, darken=0.68), 8888)
    build_autotile("cathedral", extract_square_tile(cg_img, 0, darken=0.56), extract_square_tile(cg_img, 2, darken=0.76), 9999)

    # 2. Build Multi-Variant Floor Detail Sheet (256x160 = 8 variants x 5 biomes of 32x32)
    # Row 0: Sanctuary cobble/dirt variants
    # Row 1: Cloister stone/moss/rune variants
    # Row 2: Crypt horror/volcanic variants
    # Row 3: Marsh swamp/dead forest variants
    # Row 4: Cathedral crimson gothic variants
    variants = Image.new("RGBA", (256, 160), (0, 0, 0, 0))
    for col in range(8):
        variants.paste(extract_square_tile(mv_cobble, col, darken=0.66), (col * 32, 0))
        variants.paste(extract_square_tile(dg_floor, col * 3 + 1, darken=0.72), (col * 32, 32))
        variants.paste(extract_square_tile(vi_floor if col % 2 == 0 else ph_floor, col, darken=0.66), (col * 32, 64))
        variants.paste(extract_square_tile(cf_ground if col % 2 == 0 else cf_swamp, col, darken=0.64), (col * 32, 96))
        variants.paste(extract_square_tile(cg_img, col, darken=0.68), (col * 32, 128))
    variants.save(OUT_DIR / "floor_variants.png")

    # 3. Build Expanded 256x256 (8x8 = 64 slots) Real Props & Decals Atlas!
    # Row 0 (0..7):   Walls & Core Props
    #   0: Stone Wall, 1: Crypt Wall, 2: Iron Gate, 3: Street Lamp/Brazier,
    #   4: Dungeon Pillar, 5: Tombstone, 6: Abandoned Well, 7: Eldritch Obelisk
    # Row 1 (8..15):  Interactive & Containers
    #   8: Chest Closed, 9: Chest Open, 10: Bone/Occult Altar, 11: Arcane Portal Rune,
    #   12: Breakable Urn 1, 13: Breakable Barrel, 14: Breakable Crate, 15: Breakable Urn 2
    # Row 2 (16..23): Sanctuary Village Dressing (Medieval Village Town)
    #   16: Tree 1, 17: Tree 2, 18: Blacksmith Anvil/Forge, 19: Wooden Bench,
    #   20: Wooden Fence, 21: Town Square Statue/Fountain, 22: Street Sign/Barrel, 23: Village Lantern
    # Row 3 (24..31): Gothic Dungeon & Horror Dressing
    #   24: Skeleton Pile 1, 25: Skeleton Pile 2, 26: Blood Decal 1, 27: Blood Decal 2,
    #   28: Hanging Cage/Chains, 29: Gothic Statue 1, 30: Gothic Statue 2, 31: Ritual Circle Decal
    # Row 4 (32..39): Marsh, Volcanic & Cathedral Dressing
    #   32: Creepy Lantern, 33: Graveyard Cross, 34: Volcanic Pillar, 35: Floor Spikes,
    #   36: Hanging Chains, 37: Horror Occult Totem, 38: Blue Rune Tile, 39: Purple Rune Tile
    props = Image.new("RGBA", (256, 256), (0, 0, 0, 0))

    def put(idx: int, spr: Image.Image):
        props.alpha_composite(spr, ((idx % 8) * 32, (idx // 8) * 32))

    # Row 0
    put(0, extract_square_tile(dg_floor, 18, darken=0.56))
    put(1, extract_square_tile(vi_wall, 0, darken=0.64))
    put(2, extract_prop(dg_doors, 0, darken=0.88))
    put(3, extract_prop(mv_lamps, 0, darken=0.96))
    put(4, extract_prop(dg_pillars, 0, darken=0.86))
    put(5, extract_prop(cf_tomb, 0, darken=0.86))
    put(6, extract_prop(cf_well, 0, darken=0.86))
    put(7, extract_prop(dg_occult, 0, darken=0.94))

    # Row 1
    put(8, extract_prop(dg_furn, 0, darken=0.90))
    put(9, extract_prop(dg_furn, 1, darken=0.96))
    put(10, extract_prop(dg_occult, 2, darken=0.95))
    put(11, extract_square_tile(dg_floor, 30, darken=0.95))
    put(12, extract_prop(dg_urns, 0, darken=0.92))
    put(13, extract_prop(mv_barrels, 0, darken=0.88))
    put(14, extract_prop(dg_crates, 0, darken=0.88))
    put(15, extract_prop(dg_urns, 3, darken=0.92))

    # Row 2 (Medieval Village Town props!)
    put(16, extract_prop(mv_trees, 0, darken=0.76))
    put(17, extract_prop(mv_trees, 2, darken=0.72))
    put(18, extract_prop(mv_smith, 0, darken=0.92))
    put(19, extract_prop(mv_benches, 0, darken=0.86))
    put(20, extract_prop(mv_fences, 0, darken=0.84))
    put(21, extract_prop(mv_square, 0, darken=0.90))
    put(22, extract_prop(mv_street, 0, darken=0.88))
    put(23, extract_prop(mv_lamps, 2, darken=0.95))

    # Row 3 (Dungeon + Horror props & floor decals!)
    put(24, extract_prop(dg_bones, 0, darken=0.88))
    put(25, extract_prop(dg_bones, 3, darken=0.88))
    put(26, extract_prop(dg_blood, 0, darken=0.86))
    put(27, extract_prop(dg_blood, 4, darken=0.86))
    put(28, extract_prop(cf_cages, 0, darken=0.88))
    put(29, extract_prop(ph_statues, 0, darken=0.88))
    put(30, extract_prop(ph_statues, 2, darken=0.88))
    put(31, extract_prop(cf_ritual, 0, darken=0.95))

    # Row 4 (Marsh, Volcanic, Cathedral!)
    put(32, extract_prop(cf_lantern, 0, darken=0.95))
    put(33, extract_prop(cf_grave, 0, darken=0.85))
    put(34, extract_prop(vi_pillars, 0, darken=0.86))
    put(35, extract_prop(vi_spikes, 0, darken=0.88))
    put(36, extract_prop(vi_chains, 0, darken=0.86))
    put(37, extract_prop(ph_occult, 0, darken=0.92))
    put(38, extract_square_tile(dg_floor, 39, darken=0.95))
    put(39, extract_square_tile(dg_floor, 31, darken=0.95))

    props.save(OUT_DIR / "props.png")
    print("Built 5 biome autotiles + 40-tile floor_variants.png + 40-sprite props.png!")


if __name__ == "__main__":
    main()
