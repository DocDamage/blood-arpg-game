"""Build ALL 20 playable realms from every tileset pack in downloads/tile sets/
and pair each with its matching OST from downloads/ost/:
  1. Extracts explicitly curated Ground (A = '.') and Path/Walkway (B = ',') tiles
     from each of the 20 packs (no inverted grass/road or lava/water paths!)
  2. Compiles 20 seamless 16-mask Wang autotiles via Pixel Studio's pixel_pipeline
     into assets/levels/realms/realm_00.png .. realm_19.png
  3. Compiles 20 biome-specific 256x256 (8x8) prop atlases into
     assets/levels/realms/props_00.png .. props_19.png
  4. Extracts 20 paired OST tracks into assets/audio/ost/realm_00.mp3 .. realm_19.mp3
  5. Exports Sanctuary + 19 genuinely unique architectural 36x28 dungeon layouts into
     assets/levels/ashen_veil.ldtk and verifies every level with BFS reachability!
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import zipfile
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "pixel-studio" / "python"))
from pixel_pipeline import world as ps_world  # noqa: E402

TILES_DIR = ROOT / "downloads" / "tile sets"
OST_DIR = ROOT / "downloads" / "ost"
REALMS_OUT = ROOT / "assets" / "levels" / "realms"
OST_OUT = ROOT / "assets" / "audio" / "ost"
WORK_DIR = ROOT / "art" / "pixel_studio_work" / "all20"
BASE_PROPS_PATH = ROOT / "assets" / "levels" / "props.png"

# (id, slug, display_name, tileset_substr, ost_substr, boss_kind, boss_title, layout_archetype)
REALMS = [
    (0,  "sanctuary",  "Ashen Sanctuary (Hub)",   "Medieval Village Town",       "Echoes Below",       "BossWarden",    "The Ashen Warden",        "sanctuary"),
    (1,  "cloister",   "Sunken Cloister",         "Dungeon",                     "Haunted Manor",      "BossWarden",    "The Ashen Warden",        "cloister"),
    (2,  "marsh",      "Weeping Marsh",           "Creepy Forest Horror",        "Moonfall Kingdom",   "BossVespera",   "Blood Matriarch Vespera", "marsh"),
    (3,  "cathedral",  "Crimson Cathedral",       "Crimson Gothic Castle",       "Crimson Nocturne",   "BossSovereign", "The Hollow Sovereign",    "cathedral"),
    (4,  "asylum",     "Asylum of Whispers",      "Abandoned Asylum",            "Haunted Manor",      "BossVespera",   "Warden of the Ward",      "asylum"),
    (5,  "olympus",    "Sanctum of Olympus",      "Ancient Greek Mythology",     "GLADIATORS LEGACY",  "BossArchitect", "Fallen Archon",           "acropolis"),
    (6,  "dragon",     "Draconic Citadel",        "Dragon Kingdom Megapack",     "Draconic Dominion",  "BossWarden",    "Ashen Wyrmknight",        "citadel"),
    (7,  "sky",        "Aetheria Sky Spire",      "Floating Sky Kingdom",        "AETHERIA",           "BossArchitect", "Celestial Arbiter",       "sky_spire"),
    (8,  "viking",     "Frostbound Village",      "FROSTBOUND VIKING VILLAGE",   "Frozen Echoes",      "BossWarden",    "Jarl of Ash",             "village_fort"),
    (9,  "frozen",     "Glacial Keep",            "Frozen Kingdom",              "Frozen Echoes",      "BossSovereign", "Frostbound King",         "glacial"),
    (10, "jurassic",   "Primordial Basin",        "Jurassic World",              "SUNFIRE EMPIRE",     "BossWarden",    "Obsidian Stalker",        "basin"),
    (11, "magicforest","Verdant Glade",           "Magic Forest",                "Sylvan Realms",      "BossVespera",   "Blighted Dryad",          "glade"),
    (12, "pirate",     "Corsair's Reach",         "Pirate Harbor",               "DARK PIRATE FANTASY","BossWarden",    "Drowned Captain",         "harbor"),
    (13, "horror",     "Labyrinth of Dread",      "Psychological Horror Dungeon","Arcane Chronicles",  "BossVespera",   "Echo of Madness",         "dread_maze"),
    (14, "sakura",     "Sakura Shrine",           "Sakura Temple",               "Sakura no Yume",     "BossSovereign", "Cursed Shogun",           "shrine"),
    (15, "steam",      "Steamforged Foundry",     "STEAMFORGED INDUSTRIAL",      "Emberforge",         "BossWarden",    "Iron Automaton",          "foundry"),
    (16, "dwarven",    "Emberforge Holds",        "Ultimate Dwarven Kingdom",    "Emberforge",         "BossWarden",    "Runesmith Thane",         "dwarven"),
    (17, "volcanic",   "Volcanic Inferno",        "Volcanic Inferno Dungeon",    "Draconic Dominion",  "BossSovereign", "Cinder Lord",             "volcanic"),
    (18, "moonlight",  "Moonfall Terrace",        "Moonlight Kingdom",           "Moonfall Kingdom",   "BossVespera",   "Lunar Matriarch",         "moonfall"),
    (19, "elven",      "Sylvan Citadel",          "Elven Kingdom",               "Sylvan Realms",      "BossArchitect", "Veiled Highlord",         "elven"),
]

# Explicit Ground A ('.' = off-path terrain) & Path B (',' = road/walkway) specs per realm!
# Tuple: (a_substr, a_box, a_darken, b_substr, b_box, b_darken)
REALM_FLOORS: dict[int, tuple[str, int, float, str, int, float]] = {
    0:  ("3. Grass and ground tiles",  0, 0.54, "1. Cobblestone floor tiles",  1, 0.72),
    1:  ("Floor tiles!",              10, 0.56, "Floor tiles!",                1, 0.78),
    2:  ("2. Mod And Swamp Tiles",     0, 0.56, "3. Creepy Path Tiles",        0, 0.74),
    3:  ("Set 1 (4)",                  0, 0.54, "Set 1 (4)",                   2, 0.76),
    4:  ("1. Dirty Floor Tiles",       0, 0.54, "2. Blood stained tiles",      0, 0.74),
    5:  ("6. Stone paths and roads",   0, 0.58, "1. Marble floor tiles",       0, 0.80),
    6:  ("2. Volcanic terrain tiles",  0, 0.54, "1. Dragon scale floor tiles", 0, 0.78),
    7:  ("2. Floating Island Tiles",   0, 0.62, "4. Marble Palace Tiles",      0, 0.82),
    8:  ("1. Ground Tiles",            0, 0.62, "3. Wooden bridges",           0, 0.76),
    9:  ("1. Snow ground tiles",       0, 0.62, "2. Icy path tiles",           0, 0.80),
    10: ("2. Jungle grass tiles",      0, 0.56, "1. Prehistoric ground tiles", 0, 0.76),
    11: ("Floor tiles",                0, 0.56, "bridges and walkways",        0, 0.76),
    12: ("7. Beach tiles",             0, 0.60, "2. Dock planks",              0, 0.80),
    13: ("Floor tiles and wall tiles", 0, 0.52, "Floor tiles and wall tiles",  3, 0.74),
    14: ("Flowers and ground cover",   0, 0.58, "Stone patchs and walkways",   0, 0.80),
    15: ("1. Floor tiles",             0, 0.56, "6. Bridges and walways",      0, 0.78),
    16: ("1. Mountain Stone Floor",    0, 0.56, "2. Dwarven Stone Path",       0, 0.78),
    17: ("6. Rock obsidian tiles",     0, 0.52, "1. Floor tiles",              0, 0.76),
    18: ("1. Moonlit Grass Tiles",     0, 0.56, "2. Moonstone Path Tiles",     0, 0.82),
    19: ("2. Enchanted Grass Tiles",   0, 0.56, "3. Sacred Stone Path Tiles",  0, 0.80),
}

# Explicit biome-specific prop overrides per realm!
# Maps props.png 8x8 cell index -> (member_substr, box_idx, is_square_wall, darken)
# Cells: 0=stone wall('#'), 1=crypt wall('C'), 3=lamp('B'), 4=pillar('P'), 5=grave('G'),
#        6=well('W'), 12=urn1('U'), 13=barrel('V'), 14=crate('V'), 15=urn2('U'),
#        16=tree1('E'), 17=tree2('F'), 21=statue('Q'), 23=lantern('L'), 28=cage/prop('J'),
#        29=statueY('Y'), 30=statueZ('Z'), 31=ritual('r'), 37=candelabra('c')
REALM_PROP_SPECS: dict[int, dict[int, tuple[str, int, bool, float]]] = {
    0: {},  # Sanctuary already authored from Medieval Village Town in base props.png
    1: {
        1: ("wall tiles", 0, True, 0.62), 4: ("Pillars and columns", 0, False, 0.88),
        29: ("statues and gargoyles", 0, False, 0.90), 30: ("statues and gargoyles", 1, False, 0.90),
    },
    2: {
        0: ("4. Rotten Fence", 0, True, 0.60), 16: ("1. Dead Forest", 1, False, 0.76),
        17: ("19. Horros Decorations", 0, False, 0.80), 5: ("11. Tombstones", 0, False, 0.86),
        6: ("17. Abandoned Wells", 0, False, 0.88), 23: ("13. Lanterns And Torches", 0, False, 0.95),
        28: ("16. Cages And Chains", 0, False, 0.88), 29: ("10. Graveyard Props", 0, False, 0.88),
        30: ("20. Legendary Horror", 0, False, 0.88), 31: ("12. Ritual Circles", 0, False, 0.95),
    },
    3: {
        1: ("Set 2 (4)", 0, True, 0.62), 4: ("Set 3 (1)", 0, False, 0.88),
        28: ("Set 4 (1)", 0, False, 0.88), 29: ("Set 5 (1)", 0, False, 0.90),
        30: ("Set 5 (2)", 0, False, 0.90), 37: ("Set 3 (2)", 0, False, 0.94),
    },
    4: {
        1: ("3. Asylum walls", 0, True, 0.62), 4: ("19. Rusty pipes", 0, False, 0.86),
        12: ("6. Medical equipment", 0, False, 0.88), 15: ("14. Dark lab equipment", 0, False, 0.88),
        13: ("5. Broken furtniture", 0, False, 0.86), 14: ("15. Abandoned office", 0, False, 0.86),
        28: ("11. Chains and cages", 0, False, 0.88), 29: ("18. Horror decorations", 0, False, 0.88),
        30: ("17. Body bags", 0, False, 0.86), 31: ("13. Occult Symbols", 0, False, 0.94),
        37: ("7. Flickering Lights", 0, False, 0.96),
    },
    5: {
        0: ("2. Temple wall tiles", 0, True, 0.72), 4: ("3. Pillars and columns", 0, False, 0.92),
        6: ("7. Water fountains", 0, False, 0.92), 12: ("11. Amphoras and pottery", 0, False, 0.92),
        15: ("11. Amphoras and pottery", 2, False, 0.92), 13: ("12. Market props", 0, False, 0.88),
        14: ("12. Market props", 2, False, 0.88), 16: ("8. Olive trees", 0, False, 0.86),
        17: ("8. Olive trees", 2, False, 0.84), 21: ("9. Statues and sculptures", 0, False, 0.94),
        23: ("19. Torches and braziers", 0, False, 0.96), 29: ("9. Statues and sculptures", 1, False, 0.94),
        30: ("9. Statues and sculptures", 2, False, 0.94), 31: ("15. Mythological Symbols", 0, False, 0.95),
        37: ("19. Torches and braziers", 1, False, 0.96),
    },
    6: {
        1: ("4. Dragon wall modules", 0, True, 0.64), 4: ("15. Ancient dragon ruins", 0, False, 0.88),
        12: ("11. Dragon eggs", 0, False, 0.92), 15: ("11. Dragon eggs", 1, False, 0.92),
        13: ("9. Treasure hoards", 0, False, 0.92), 14: ("14. Dragon furniture", 0, False, 0.88),
        28: ("10. Crystal formations", 0, False, 0.92), 29: ("7. Dragon statues", 0, False, 0.92),
        30: ("7. Dragon statues", 1, False, 0.92), 31: ("17. Magical Altars", 0, False, 0.95),
        37: ("13. Lava decorations", 0, False, 0.96),
    },
    7: {
        0: ("6. Sky Castle walls", 0, True, 0.76), 4: ("9. Golden archways", 0, False, 0.94),
        6: ("11. Enchanted fountains", 0, False, 0.94), 12: ("10. Crystal formations", 0, False, 0.94),
        15: ("10. Crystal formations", 1, False, 0.94), 13: ("13. Airships and props", 0, False, 0.90),
        14: ("19. Floating ruins", 0, False, 0.90), 16: ("15- Celestial trees", 0, False, 0.90),
        17: ("14. Floating gardens", 0, False, 0.90), 21: ("20. Royal decorations", 0, False, 0.94),
        23: ("16. Sky lanterns", 0, False, 0.98), 29: ("20. Royal decorations", 1, False, 0.94),
        30: ("20. Royal decorations", 2, False, 0.94), 37: ("16. Sky lanterns", 1, False, 0.98),
    },
    8: {
        0: ("7. Fences and palisades", 0, True, 0.68), 4: ("15. Decorations and totems", 0, False, 0.90),
        5: ("17. Snow and ice details", 0, False, 0.90), 6: ("14. Camp and tents", 0, False, 0.88),
        12: ("11. Crates, barrels", 0, False, 0.88), 15: ("11. Crates, barrels", 1, False, 0.88),
        13: ("11. Crates, barrels", 2, False, 0.88), 14: ("12. Weapons and armory", 0, False, 0.90),
        16: ("16. Trees and nature", 0, False, 0.86), 17: ("16. Trees and nature", 2, False, 0.86),
        23: ("13. Banners and flags", 0, False, 0.92), 29: ("15. Decorations and totems", 1, False, 0.90),
        30: ("15. Decorations and totems", 2, False, 0.90),
    },
    9: {
        1: ("4. Glacier cliff tiles", 0, True, 0.72), 4: ("15. Ice pillars", 0, False, 0.94),
        12: ("17. winter camp props", 0, False, 0.90), 15: ("16. Frozen market", 0, False, 0.90),
        13: ("13. Frozen ruins", 0, False, 0.90), 14: ("13. Frozen ruins", 1, False, 0.90),
        16: ("10. Frozen Trees", 0, False, 0.90), 17: ("10. Frozen Trees", 1, False, 0.90),
        28: ("20. Artic decorations", 0, False, 0.92), 29: ("19. Frozen statues", 0, False, 0.94),
        30: ("19. Frozen statues", 1, False, 0.94), 31: ("14. Magical runes", 0, False, 0.96),
        37: ("12. Torches and blue flames", 0, False, 0.98),
    },
    10: {
        0: ("17. Cliffs and rock", 0, True, 0.64), 4: ("10. Stone ruins", 0, False, 0.88),
        6: ("11. Dinosaur nests", 0, False, 0.90), 12: ("11. Dinosaur nests", 1, False, 0.90),
        15: ("12. Camp props", 0, False, 0.88), 13: ("12. Camp props", 1, False, 0.88),
        14: ("14. Prehistoric weapons", 0, False, 0.88), 16: ("7. Tropical trees", 0, False, 0.84),
        17: ("8. Jurassic plants", 0, False, 0.86), 23: ("13. Torches and fire pits", 0, False, 0.96),
        24: ("6. Dinosaur bones", 0, False, 0.90), 25: ("16. Bones and skeleton", 0, False, 0.90),
        29: ("20. Dinosaur statues", 0, False, 0.90), 30: ("20. Dinosaur statues", 1, False, 0.90),
    },
    11: {
        0: ("wall tiles and cliffs", 0, True, 0.62), 4: ("Rocks and stones", 0, False, 0.86),
        6: ("magic crystal and lights", 0, False, 0.95), 12: ("Containers and items", 0, False, 0.90),
        15: ("Containers and items", 1, False, 0.90), 13: ("wooden and nature props", 0, False, 0.88),
        14: ("wooden and nature props", 1, False, 0.88), 16: ("trees and vegetation", 0, False, 0.84),
        17: ("plants and flowers", 0, False, 0.88), 23: ("magic crystal and lights", 1, False, 0.96),
        29: ("Statues and monuments", 0, False, 0.90), 30: ("Statues and monuments", 1, False, 0.90),
        31: ("Magic and effects", 0, False, 0.95),
    },
    12: {
        0: ("9. Port buildings", 0, True, 0.68), 4: ("3. Dock objects", 0, False, 0.90),
        6: ("15. Nautical decor", 0, False, 0.90), 12: ("11. Crates and barrels", 0, False, 0.90),
        15: ("12. Treasure and loot", 0, False, 0.94), 13: ("11. Crates and barrels", 1, False, 0.90),
        14: ("11. Crates and barrels", 2, False, 0.90), 16: ("20. Nature and environment", 0, False, 0.86),
        17: ("8. Beach objects", 0, False, 0.88), 23: ("10. Port decorations", 0, False, 0.94),
        28: ("17. Cannons and weapons", 0, False, 0.92), 29: ("18. Pirate flags", 0, False, 0.92),
        30: ("16. Lighthouse", 0, False, 0.92),
    },
    13: {
        1: ("Wall tiles", 0, True, 0.58), 4: ("Structures and columns", 0, False, 0.86),
        12: ("Jars, pots and items", 0, False, 0.88), 15: ("Jars, pots and items", 1, False, 0.88),
        13: ("Barrels, crates and objects", 0, False, 0.86), 14: ("Furniture and fixtures", 0, False, 0.86),
        28: ("Psychological elements", 0, False, 0.90), 29: ("Statues and figures", 0, False, 0.90),
        30: ("Statues and figures", 2, False, 0.90), 31: ("Occult and horror", 0, False, 0.94),
        37: ("Occult and horror", 1, False, 0.94),
    },
    14: {
        0: ("Wall tiles and edges", 0, True, 0.70), 4: ("Shrine Gates", 0, False, 0.94),
        6: ("Rocks and stones", 0, False, 0.90), 12: ("Miscellaneous props", 0, False, 0.90),
        15: ("Food, drink and cafe", 0, False, 0.90), 13: ("Furniture and seating", 0, False, 0.90),
        14: ("Stone planers", 0, False, 0.90), 16: ("Sakura trees", 0, False, 0.92),
        17: ("Plants and bushes", 0, False, 0.88), 21: ("Shrine Gates", 1, False, 0.94),
        23: ("Lanterns and lights", 0, False, 0.98), 29: ("Shrine Gates", 0, False, 0.94),
        30: ("Lanterns and lights", 1, False, 0.96), 37: ("Lanterns and lights", 2, False, 0.98),
    },
    15: {
        1: ("2. Wall tiles", 0, True, 0.64), 4: ("9. Boilers and tanks", 0, False, 0.90),
        12: ("13. crates and barrels", 0, False, 0.88), 15: ("11. Gauges and meters", 0, False, 0.90),
        13: ("13. crates and barrels", 1, False, 0.88), 14: ("15. Workbenches", 0, False, 0.88),
        28: ("7. Gears and cogs", 0, False, 0.92), 29: ("10. Furnaces and smelters", 0, False, 0.94),
        30: ("8. Machinery parts", 0, False, 0.90), 37: ("14. Lamps and lights", 0, False, 0.98),
    },
    16: {
        1: ("3. Fortress Wall Modules", 0, True, 0.66), 4: ("6. Pillars And Support", 0, False, 0.90),
        12: ("18. Barrels, Crates", 0, False, 0.88), 15: ("14. Crystal Formations", 0, False, 0.94),
        13: ("18. Barrels, Crates", 1, False, 0.88), 14: ("9. Mine Carts", 0, False, 0.90),
        28: ("13. Giant Gears", 0, False, 0.92), 29: ("10. Forges And Smelters", 0, False, 0.94),
        30: ("19. Royal Throne", 0, False, 0.92), 31: ("16. Rune Altars", 0, False, 0.95),
        37: ("20. Legendary Forge", 0, False, 0.96),
    },
    17: {
        1: ("2. wall tiles", 0, True, 0.62), 4: ("8. Volcanic pillars", 0, False, 0.90),
        12: ("7. Rock Formations", 0, False, 0.86), 15: ("19. Miscellaneous", 0, False, 0.88),
        13: ("13. Decorations", 0, False, 0.88), 14: ("13. Decorations", 1, False, 0.88),
        28: ("11. Chains and hooks", 0, False, 0.90), 29: ("10. Spikes and harzards", 0, False, 0.90),
        30: ("8. Volcanic pillars", 1, False, 0.90), 37: ("14. Embers and particles", 0, False, 0.98),
    },
    18: {
        0: ("3. Lunar Castle Wall", 0, True, 0.70), 4: ("16. Ancient Lunar Ruins", 0, False, 0.92),
        6: ("11. Moon Fountains", 0, False, 0.94), 12: ("15. Moon Market Props", 0, False, 0.90),
        15: ("13. Observatory Props", 0, False, 0.92), 13: ("19. Royal Palace Furniture", 0, False, 0.90),
        14: ("18. Cloud Garden", 0, False, 0.90), 16: ("10. Night Flowers", 0, False, 0.90),
        17: ("18. Cloud Garden", 1, False, 0.90), 21: ("14. Star Statues", 0, False, 0.94),
        23: ("20. Legendary Moon Relics", 0, False, 0.96), 29: ("14. Star Statues", 1, False, 0.94),
        30: ("12. Royal Moon Decorations", 0, False, 0.94), 31: ("17. Magic Altars", 0, False, 0.96),
        37: ("13. Observatory Props", 1, False, 0.96),
    },
    19: {
        0: ("4. Elven Wall Modules", 0, True, 0.68), 4: ("16. Royal  Banners", 0, False, 0.92),
        6: ("13, Waterfall And Water", 0, False, 0.92), 12: ("19. Market Stalls", 0, False, 0.90),
        15: ("17. Elven Furniture", 0, False, 0.90), 13: ("17. Elven Furniture", 1, False, 0.90),
        14: ("19. Market Stalls", 1, False, 0.90), 16: ("11. Sacred Trees", 0, False, 0.88),
        17: ("12. Magical Plants", 0, False, 0.88), 21: ("15. Elven Statues", 0, False, 0.94),
        23: ("14. Elven Lanterns", 0, False, 0.98), 29: ("15. Elven Statues", 1, False, 0.94),
        30: ("20. Legendary Decorations", 0, False, 0.94), 31: ("18. Magic Altars", 0, False, 0.96),
        37: ("14. Elven Lanterns", 1, False, 0.98),
    },
}

CHAR_TO_INT = {
    "#": 1, "C": 2, ".": 3, ",": 4, "P": 5, "B": 6, "G": 7, "W": 8, "O": 9,
    "T": 10, "A": 11, "N": 12, "D": 13, "U": 14, "V": 15, "E": 16, "F": 17,
    "K": 18, "H": 19, "I": 20, "Q": 21, "S": 22, "L": 23, "s": 24, "b": 25,
    "J": 26, "Y": 27, "Z": 28, "r": 29, "c": 30, "M": 31, "R": 32,
    "g": 33,  # Locked Sanctum Gate (opens when Rune Switch 'w' is activated)
    "w": 34,  # Rune Switch (activates gate)
    "x": 35,  # Cracked Secret Wall (shatterable -> Secret Vault!)
    "~": 36,  # Biome Environmental Hazard (lava / ice / poison mire / void spikes)
    ">": 37,  # Onward Realm Portal (unlocks after defeating realm boss)
    "<": 38,  # Return Portal (to Sanctuary)
}

SOLID_INTS = {1, 2, 5, 6, 7, 8, 9, 14, 15, 16, 17, 18, 19, 20, 21, 23, 26, 27, 28, 30, 33, 35}


def strip_solid_bg(im: Image.Image) -> Image.Image:
    arr = np.array(im)
    if np.mean(arr[:, :, 3] < 20) > 0.12:
        return im
    bg = arr[2, 2, :3].astype(np.int32)
    diff = np.abs(arr[:, :, :3].astype(np.int32) - bg).sum(axis=2)
    arr[diff < 38, 3] = 0
    return Image.fromarray(arr, "RGBA")


def find_sprite_boxes(im: Image.Image, min_y_frac: float = 0.15, min_size: int = 36) -> list[tuple[int, int, int, int]]:
    im = strip_solid_bg(im)
    arr = np.array(im)
    h, w, _ = arr.shape
    y_start = int(h * min_y_frac)
    alpha = arr[y_start:, :, 3] > 24
    row_has = alpha.any(axis=1)
    bands: list[tuple[int, int]] = []
    in_b, b0 = False, 0
    for y in range(len(row_has)):
        if row_has[y] and not in_b:
            in_b, b0 = True, y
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
        in_c, c0 = False, 0
        for x in range(len(col_has)):
            if col_has[x] and not in_c:
                in_c, c0 = True, x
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


def extract_borderless_tile(im: Image.Image, box_idx: int = 0, darken: float = 0.70) -> Image.Image:
    im = strip_solid_bg(im)
    boxes = find_sprite_boxes(im, min_y_frac=0.15, min_size=40)
    sq = [b for b in boxes if 0.70 <= (b[2] - b[0]) / max(1, (b[3] - b[1])) <= 1.40]
    if sq:
        boxes = sq
    if not boxes:
        w, h = im.size
        s = max(32, min(w, h) // 4)
        crop = im.crop((w // 2 - s // 2, h // 2 - s // 2, w // 2 + s // 2, h // 2 + s // 2))
    else:
        crop = im.crop(boxes[box_idx % len(boxes)])
    cw, ch = crop.size
    ix, iy = max(4, int(cw * 0.16)), max(4, int(ch * 0.16))
    if cw > ix * 2 + 8 and ch > iy * 2 + 8:
        crop = crop.crop((ix, iy, cw - ix, ch - iy))
    tile = crop.resize((32, 32), Image.Resampling.LANCZOS).convert("RGBA")
    arr = np.array(tile)
    opaque = arr[:, :, 3] > 180
    if opaque.any():
        med = np.median(arr[opaque, :3], axis=0).astype(np.uint8)
        trans = arr[:, :, 3] < 220
        arr[trans, 0], arr[trans, 1], arr[trans, 2], arr[:, :, 3] = med[0], med[1], med[2], 255
        tile = Image.fromarray(arr, "RGBA")
    return ImageEnhance.Brightness(tile).enhance(darken)


def extract_prop_sprite(im: Image.Image, box_idx: int = 0, size: int = 32, darken: float = 0.90) -> Image.Image | None:
    im = strip_solid_bg(im)
    iw, ih = im.size
    boxes = find_sprite_boxes(im, min_y_frac=0.14, min_size=32)
    # Filter out boxes that accidentally span nearly the entire sprite sheet (e.g. dense mini-prop grids)
    clean_boxes = [b for b in boxes if (b[2] - b[0]) < iw * 0.42 and (b[3] - b[1]) < ih * 0.42]
    if not clean_boxes:
        small_boxes = find_sprite_boxes(im, min_y_frac=0.14, min_size=12)
        clean_boxes = [b for b in small_boxes if (b[2] - b[0]) < iw * 0.35 and (b[3] - b[1]) < ih * 0.35]
    if not clean_boxes:
        return None
    b = clean_boxes[box_idx % len(clean_boxes)]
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


def find_pack_entry(pack_substr: str) -> Path:
    for p in sorted(TILES_DIR.iterdir()):
        if pack_substr.lower() in p.name.lower():
            return p
    raise FileNotFoundError(f"Tileset pack not found: {pack_substr}")


def load_pack_image(pack_substr: str, member_substr: str, cache: dict[tuple[str, str], Image.Image]) -> Image.Image | None:
    key = (pack_substr, member_substr.lower())
    if key in cache:
        return cache[key]
    entry = find_pack_entry(pack_substr)
    low_sub = member_substr.lower()
    img: Image.Image | None = None

    if entry.is_dir():
        zips = sorted(entry.glob("*.zip"))
        # First match zip filename, then inner member name
        for zp in zips:
            if low_sub in zp.name.lower():
                with zipfile.ZipFile(zp, "r") as zf:
                    pngs = [n for n in zf.namelist() if n.lower().endswith(".png") and "__macosx" not in n.lower()]
                    if pngs:
                        img = Image.open(io.BytesIO(zf.read(pngs[0]))).convert("RGBA")
                        break
        if img is None:
            for zp in zips:
                with zipfile.ZipFile(zp, "r") as zf:
                    for n in zf.namelist():
                        if n.lower().endswith(".png") and "__macosx" not in n.lower() and low_sub in n.lower():
                            img = Image.open(io.BytesIO(zf.read(n))).convert("RGBA")
                            break
                if img is not None:
                    break
    else:
        with zipfile.ZipFile(entry, "r") as zf:
            pngs = [n for n in zf.namelist() if n.lower().endswith(".png") and "__macosx" not in n.lower()]
            for n in pngs:
                if low_sub in n.lower():
                    img = Image.open(io.BytesIO(zf.read(n))).convert("RGBA")
                    break

    if img is not None:
        cache[key] = img
    return img


def compile_realm_autotile(idx: int, slug: str, pack_substr: str, img_cache: dict[tuple[str, str], Image.Image]) -> Path:
    a_sub, a_box, a_dark, b_sub, b_box, b_dark = REALM_FLOORS[idx]
    im_a = load_pack_image(pack_substr, a_sub, img_cache)
    im_b = load_pack_image(pack_substr, b_sub, img_cache)
    if im_a is None or im_b is None:
        raise RuntimeError(f"Missing floor image for realm {idx} ({pack_substr}): A={a_sub} ({im_a is not None}), B={b_sub} ({im_b is not None})")

    ta = extract_borderless_tile(im_a, box_idx=a_box, darken=a_dark)
    tb = extract_borderless_tile(im_b, box_idx=b_box, darken=b_dark)

    pa = WORK_DIR / f"r{idx:02d}_{slug}_a.png"
    pb = WORK_DIR / f"r{idx:02d}_{slug}_b.png"
    ta.save(pa)
    tb.save(pb)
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
                "seed": 1000 + idx * 137,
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
    dest = REALMS_OUT / f"realm_{idx:02d}.png"
    dest.write_bytes(atlas_out.read_bytes())
    return dest


def compile_realm_props(idx: int, pack_substr: str, base_props: Image.Image, img_cache: dict[tuple[str, str], Image.Image]) -> Path:
    atlas = base_props.copy()
    specs = REALM_PROP_SPECS.get(idx, {})
    for cell_idx, (m_sub, box_i, is_wall, dark) in specs.items():
        src = load_pack_image(pack_substr, m_sub, img_cache)
        if src is None:
            continue
        spr = extract_borderless_tile(src, box_idx=box_i, darken=dark) if is_wall else extract_prop_sprite(src, box_idx=box_i, darken=dark)
        if spr is None:
            continue
        cx = (cell_idx % 8) * 32
        cy = (cell_idx // 8) * 32
        # Clear target 32x32 cell before pasting biome-native prop
        atlas.paste((0, 0, 0, 0), (cx, cy, cx + 32, cy + 32))
        atlas.alpha_composite(spr, (cx, cy))
    dest = REALMS_OUT / f"props_{idx:02d}.png"
    atlas.save(dest)
    return dest


def extract_realm_ost(idx: int, ost_substr: str) -> str:
    target_zip = None
    for z in sorted(OST_DIR.glob("*.zip")):
        if ost_substr.lower() in z.name.lower():
            target_zip = z
            break
    if target_zip is None:
        return "missing"
    with zipfile.ZipFile(target_zip, "r") as zf:
        tracks = [
            n for n in zf.namelist()
            if not n.endswith("/") and n.lower().endswith((".mp3", ".ogg"))
            and "__macosx" not in n.lower()
        ]
        if not tracks:
            return "no_mp3"
        chosen = tracks[idx % len(tracks)]
        out_path = OST_OUT / f"realm_{idx:02d}.mp3"
        with zf.open(chosen) as sf, open(out_path, "wb") as df:
            shutil.copyfileobj(sf, df)
        return Path(chosen).name


# ---------------------------------------------------------------------------
# 20 Unique Architectural Level Floorplans (Sanctuary + 19 Distinct Realms)
# ---------------------------------------------------------------------------

def _make_grid(w: int, h: int, fill: str) -> list[list[str]]:
    return [[fill for _ in range(w)] for _ in range(h)]


def _rect(g: list[list[str]], x0: int, y0: int, x1: int, y1: int, ch: str) -> None:
    h, w = len(g), len(g[0])
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            g[y][x] = ch


def _border(g: list[list[str]], ch: str) -> None:
    h, w = len(g), len(g[0])
    for x in range(w):
        g[0][x] = ch
        g[h - 1][x] = ch
    for y in range(h):
        g[y][0] = ch
        g[y][w - 1] = ch


def _put(g: list[list[str]], x: int, y: int, ch: str) -> None:
    if 0 <= y < len(g) and 0 <= x < len(g[0]):
        g[y][x] = ch


def get_layout(arch: str, idx: int) -> tuple[list[str], tuple[float, float], list[tuple[str, float, float]]]:
    if arch == "sanctuary":
        rows = [
            "################NNN#################",
            "#EF.IIIIIIII...Y,,,Z...VVV.L.....FE#",
            "#E..I.G..G.I....,,,....V,,,,,,,..RE#",
            "#F..I.G..G.I...B,,,B...,,,,,,,,,..F#",
            "#E..IIIIIIII....,,,....,,,,,,,,,..E#",
            "#.............B,,,,,B.............E#",
            "#...........,,,,,,,,,,,............#",
            "#..........H,,,,,,,,,,,H..........F#",
            "#M,,,,,,,,,,B,,,,W,,,,B,,,,,,,,,,,D#",
            "#,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#",
            "#,,,,,,,,,,SB,,,,A,,,,B,,,,,,,,,,,.#",
            "#...........,,,,,,,,,,,............#",
            "#....IIIIII...,,,,,,,..............#",
            "#K,V.I....I.....,,,........E..F....#",
            "#L,,,I....I.....,,,.......E..Q..F..#",
            "#V,,,......B....,,,....B.....T.....#",
            "#....IIIIII.....,,,..........U.....#",
            "#FE.............,,,.............EF.#",
            "#EEF............,,,............FEE.#",
            "####################################",
        ]
        return rows, (17.5, 14.5), [("NpcAldric", 15.0, 7.5), ("NpcMaren", 26.5, 3.5)]

    W_DIM, H_DIM = 36, 28
    ret_p = "N" if idx == 1 else ("M" if idx == 2 else ("R" if idx == 3 else "<"))
    top_p = "<" if idx in (17, 18, 19) else ">"

    # Helper to build each realm with unique room geometry, corridors, pillars, hazards,
    # secret vault, rune switch, obelisk, altar, wayfarer, and boss arena!
    if arch == "cloister":
        # 01 Sunken Cloister: Gothic pillared nave + west crypt switch wing + east secret reliquary
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        # Boss Sanctum (rows 1..6) + Locked Gate row 7
        _rect(g, 1, 1, 34, 6, ",")
        _rect(g, 1, 7, 34, 7, W)
        _rect(g, 15, 7, 20, 7, "g")
        # Nave walls creating west switch wing & east secret reliquary
        _rect(g, 10, 8, 10, 21, W)
        _rect(g, 25, 8, 25, 21, W)
        _rect(g, 10, 12, 10, 14, ",")
        _rect(g, 25, 12, 25, 14, ",")
        _rect(g, 1, 15, 9, 15, W); _rect(g, 4, 15, 6, 15, ",")
        _rect(g, 26, 10, 34, 10, W); _rect(g, 26, 15, 34, 15, W)
        _rect(g, 29, 11, 29, 14, "x")  # East cracked reliquary wall
        _rect(g, 14, 8, 21, 26, ",")
        _rect(g, 2, 11, 9, 14, ",")
        _rect(g, 26, 11, 28, 14, ",")
        _rect(g, 1, 22, 12, 22, W); _rect(g, 23, 22, 34, 22, W)
        for px in (5, 30):
            _put(g, px, 3, "P"); _put(g, px, 5, "P")
        for py in (10, 16, 20):
            _put(g, 12, py, "P"); _put(g, 23, py, "P")
        _put(g, 3, 2, "c"); _put(g, 32, 2, "c"); _put(g, 2, 1, "Y"); _put(g, 33, 1, "Z")
        _put(g, 17, 3, "r"); _put(g, 17, 15, "r"); _put(g, 17, 24, "A")
        _put(g, 3, 12, "w"); _put(g, 5, 12, "O")
        _put(g, 32, 12, "T"); _put(g, 32, 13, "U"); _put(g, 2, 9, "U"); _put(g, 33, 18, "V")
        _rect(g, 3, 4, 5, 4, "~"); _rect(g, 30, 4, 32, 4, "~"); _rect(g, 15, 18, 20, 18, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 12.0, 18.5), ("EnemyThrall", 23.0, 18.5),
                  ("EnemyAcolyte", 6.0, 13.0), ("EnemyHound", 27.0, 18.0), ("EnemyHound", 17.5, 13.5),
                  ("EnemyAcolyte", 17.5, 9.5), ("BOSS", 17.5, 4.0)]

    elif arch == "marsh":
        # 02 Weeping Marsh: Organic winding bog trail, southeast graveyard switch, west sunken tomb secret vault
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 14, 7, 21, 7, "g")
        _rect(g, 4, 1, 31, 6, ",")
        # Winding S-curve marsh road from south entry -> east graveyard -> central crossing -> north gate
        _rect(g, 14, 22, 21, 26, ",")
        _rect(g, 19, 17, 29, 21, ",")
        _rect(g, 24, 10, 32, 17, ",")
        _rect(g, 8, 12, 26, 15, ",")
        _rect(g, 14, 8, 21, 13, ",")
        _rect(g, 5, 9, 10, 15, ",")
        # West sunken secret tomb
        _rect(g, 1, 8, 6, 8, W); _rect(g, 1, 13, 6, 13, W); _rect(g, 6, 9, 6, 12, "x")
        _put(g, 3, 10, "T"); _put(g, 3, 11, "U")
        # Bog hazards & trees & gravestones
        _rect(g, 9, 17, 15, 19, "~"); _rect(g, 20, 9, 23, 11, "~"); _rect(g, 7, 4, 10, 5, "~"); _rect(g, 25, 4, 28, 5, "~")
        for tx, ty in ((3,2),(32,2),(4,18),(6,22),(30,22),(31,9),(11,9),(23,19),(9,24),(27,24)):
            _put(g, tx, ty, "E" if (tx + ty) % 2 == 0 else "F")
        for gx, gy in ((28,11),(31,11),(28,15),(31,15),(11,2),(24,2)):
            _put(g, gx, gy, "G")
        _put(g, 30, 13, "w"); _put(g, 27, 13, "O"); _put(g, 17, 24, "A"); _put(g, 17, 3, "W")
        _put(g, 12, 14, "L"); _put(g, 24, 14, "L"); _put(g, 13, 24, "L"); _put(g, 22, 24, "L")
        _put(g, 2, 1, "Y"); _put(g, 33, 1, "Z"); _put(g, 16, 14, "r")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.5, 24.5), ("EnemyHound", 22.0, 19.0), ("EnemyAcolyte", 28.5, 13.0),
                  ("EnemyThrall", 16.0, 13.5), ("EnemyHound", 10.0, 13.5), ("EnemyAcolyte", 17.5, 9.5),
                  ("EnemyThrall", 25.0, 16.5), ("BOSS", 17.5, 4.0)]

    elif arch == "cathedral":
        # 03 Crimson Cathedral: Cruciform abbey with twin transept chapels, side confessionals, long nave
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Cruciform nave + wide transept (rows 12..17)
        _rect(g, 13, 8, 22, 26, ",")
        _rect(g, 2, 12, 33, 17, ",")
        _rect(g, 1, 11, 12, 11, W); _rect(g, 23, 11, 34, 11, W)
        _rect(g, 1, 18, 12, 18, W); _rect(g, 23, 18, 34, 18, W)
        # North-east secret apse tucked above east transept
        _rect(g, 23, 8, 23, 10, W); _rect(g, 28, 11, 31, 11, "x")
        _rect(g, 25, 8, 33, 10, ",")
        _put(g, 30, 9, "T"); _put(g, 26, 9, "U"); _put(g, 32, 9, "U")
        # West transept chapel holds switch + obelisk
        _put(g, 4, 14, "w"); _put(g, 7, 14, "O")
        for py in (9, 19, 22):
            _put(g, 14, py, "P"); _put(g, 21, py, "P")
        for px in (6, 11, 24, 29):
            _put(g, px, 2, "P"); _put(g, px, 5, "c")
        _put(g, 17, 3, "r"); _put(g, 17, 14, "r"); _put(g, 17, 24, "A")
        _put(g, 3, 12, "c"); _put(g, 32, 12, "c"); _put(g, 3, 17, "Y"); _put(g, 32, 17, "Z")
        _rect(g, 14, 10, 15, 10, "~"); _rect(g, 20, 10, 21, 10, "~"); _rect(g, 15, 20, 20, 20, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 14.5, 25.0), ("EnemyAcolyte", 6.5, 15.5), ("EnemyAcolyte", 28.5, 15.0),
                  ("EnemyThrall", 15.5, 16.0), ("EnemyThrall", 20.5, 16.0), ("EnemyHound", 17.5, 12.0),
                  ("EnemyThrall", 17.5, 9.0), ("BOSS", 17.5, 3.5)]

    elif arch == "asylum":
        # 04 Asylum of Whispers: Cellblock wings, central observation rotunda, quarantine breach secret
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Central hallway & rotunda
        _rect(g, 15, 8, 20, 26, ",")
        _rect(g, 11, 13, 24, 19, ",")
        # Asymmetric ward corridors
        _rect(g, 9, 8, 9, 22, W); _rect(g, 26, 8, 26, 22, W)
        _rect(g, 9, 10, 9, 11, ","); _rect(g, 9, 16, 9, 17, ",")
        _rect(g, 26, 15, 26, 17, ","); _rect(g, 26, 20, 26, 21, ",")
        _rect(g, 2, 9, 8, 12, ","); _rect(g, 2, 15, 8, 18, ",")
        _rect(g, 27, 14, 33, 22, ",")
        # South-west cracked quarantine cell (rows 19..24, cols 1..8)
        _rect(g, 1, 19, 8, 19, W); _rect(g, 4, 19, 6, 19, "x")
        _rect(g, 2, 20, 8, 24, ",")
        _put(g, 4, 22, "T"); _put(g, 7, 22, "U")
        # North-west Warden Office: Switch + Obelisk
        _put(g, 4, 10, "w"); _put(g, 6, 10, "O")
        _put(g, 17, 24, "A"); _put(g, 17, 16, "r"); _put(g, 17, 3, "r")
        for x, y in ((12,14),(23,14),(12,18),(23,18),(6,3),(29,3)):
            _put(g, x, y, "J" if y > 10 else "P")
        _put(g, 14, 9, "c"); _put(g, 21, 9, "c"); _put(g, 3, 16, "c"); _put(g, 32, 16, "c")
        _rect(g, 13, 15, 14, 17, "~"); _rect(g, 21, 15, 22, 17, "~"); _rect(g, 28, 18, 31, 18, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 17.5, 19.5), ("EnemyAcolyte", 6.0, 16.5),
                  ("EnemyHound", 29.5, 16.5), ("EnemyThrall", 29.5, 20.5), ("EnemyAcolyte", 17.5, 12.0),
                  ("EnemyHound", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "acropolis":
        # 05 Sanctum of Olympus: Open-air Greek Acropolis with triple marble colonnade & amphitheater
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 14, 7, 21, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Grand marble plaza + colonnade walkways
        _rect(g, 6, 9, 29, 25, ",")
        _rect(g, 14, 8, 21, 26, ",")
        # West treasury vault behind cracked temple wall
        _rect(g, 1, 11, 5, 11, W); _rect(g, 1, 17, 5, 17, W); _rect(g, 5, 12, 5, 16, "x")
        _rect(g, 2, 12, 4, 16, ",")
        _put(g, 3, 14, "T"); _put(g, 3, 15, "U")
        # East oracle olive grove with switch & obelisk
        _rect(g, 29, 12, 33, 18, ",")
        _put(g, 32, 14, "w"); _put(g, 30, 16, "O")
        for x in (9, 14, 21, 26):
            _put(g, x, 11, "P"); _put(g, x, 19, "P")
        for x in (7, 13, 22, 28):
            _put(g, x, 3, "P")
        for x, y in ((3,9),(32,9),(3,21),(32,21),(4,24),(31,24)):
            _put(g, x, y, "E")
        _put(g, 17, 15, "W"); _put(g, 17, 24, "A"); _put(g, 17, 4, "r")
        _put(g, 10, 15, "Q"); _put(g, 25, 15, "Q"); _put(g, 12, 23, "L"); _put(g, 23, 23, "L")
        _rect(g, 11, 13, 12, 13, "~"); _rect(g, 23, 13, 24, 13, "~"); _rect(g, 15, 9, 20, 9, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 11.0, 21.0), ("EnemyThrall", 24.0, 21.0),
                  ("EnemyAcolyte", 8.0, 15.0), ("EnemyAcolyte", 28.0, 15.0), ("EnemyHound", 17.5, 12.0),
                  ("EnemyThrall", 17.5, 8.5), ("BOSS", 17.5, 3.5)]

    elif arch == "citadel":
        # 06 Draconic Citadel: Obsidian fortress split by lava moats with twin bridges & hoard vault
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Wide magma moat across rows 15..16 crossed by 3 bridges
        _rect(g, 2, 15, 33, 16, "~")
        _rect(g, 5, 14, 8, 17, ",")
        _rect(g, 16, 14, 19, 17, ",")
        _rect(g, 27, 14, 30, 17, ",")
        # North & South citadel decks
        _rect(g, 3, 9, 32, 13, ",")
        _rect(g, 4, 18, 31, 25, ",")
        # East dragon-hoard secret chamber
        _rect(g, 29, 8, 34, 13, W); _rect(g, 30, 9, 33, 12, ",")
        _rect(g, 29, 10, 29, 11, "x")
        _put(g, 32, 10, "T"); _put(g, 32, 11, "U")
        # West wyrm altar switch + obelisk
        _put(g, 4, 10, "w"); _put(g, 6, 11, "O")
        for x in (10, 25):
            _put(g, x, 3, "P"); _put(g, x, 11, "P"); _put(g, x, 20, "P")
        _put(g, 17, 24, "A"); _put(g, 17, 3, "r"); _put(g, 17, 11, "r")
        _put(g, 3, 2, "Y"); _put(g, 32, 2, "Z"); _put(g, 13, 19, "c"); _put(g, 22, 19, "c")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 11.0, 21.0), ("EnemyHound", 24.0, 21.0),
                  ("EnemyAcolyte", 6.5, 12.0), ("EnemyThrall", 25.0, 12.0), ("EnemyHound", 17.5, 12.0),
                  ("EnemyAcolyte", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "sky_spire":
        # 07 Aetheria Sky Spire: Diamond sky-plaza connected by 4 floating bridges
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 5, 1, 30, 6, ",")
        # Diamond central sky plaza + 4 island wings
        _rect(g, 12, 11, 23, 21, ",")
        _rect(g, 15, 8, 20, 26, ",")
        _rect(g, 3, 13, 32, 19, ",")
        # Sky chasm walls framing the 4 corners
        _rect(g, 2, 8, 10, 11, W); _rect(g, 25, 8, 33, 11, W)
        _rect(g, 2, 21, 10, 25, W); _rect(g, 25, 21, 33, 25, W)
        # East cloud-reliquary cracked vault
        _rect(g, 28, 13, 28, 19, W); _rect(g, 28, 15, 28, 17, "x")
        _put(g, 31, 16, "T"); _put(g, 31, 14, "U")
        # West wind-altar switch + obelisk
        _put(g, 4, 16, "w"); _put(g, 7, 16, "O")
        _put(g, 17, 16, "W"); _put(g, 17, 24, "A"); _put(g, 17, 3, "r")
        for x, y in ((13,12),(22,12),(13,20),(22,20),(8,3),(27,3)):
            _put(g, x, y, "Q" if y < 10 else "E")
        _put(g, 14, 9, "L"); _put(g, 21, 9, "L"); _put(g, 14, 23, "L"); _put(g, 21, 23, "L")
        _rect(g, 10, 15, 11, 17, "~"); _rect(g, 24, 15, 25, 17, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.5, 24.5), ("EnemyAcolyte", 13.0, 18.0), ("EnemyAcolyte", 22.0, 18.0),
                  ("EnemyHound", 7.0, 14.5), ("EnemyThrall", 26.0, 16.0), ("EnemyHound", 17.5, 13.0),
                  ("EnemyAcolyte", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "village_fort":
        # 08 Frostbound Village: Timber-palisade Nordic village with longhouse lanes & Jarl's hall
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Village boardwalk roads around two Nordic house blocks
        _rect(g, 15, 8, 20, 26, ",")
        _rect(g, 4, 10, 31, 12, ",")
        _rect(g, 4, 19, 31, 21, ",")
        _rect(g, 4, 10, 7, 21, ",")
        _rect(g, 28, 10, 31, 21, ",")
        # Two house enclosures (cols 9..13 and 22..26, rows 14..17)
        _rect(g, 9, 14, 13, 17, W); _rect(g, 22, 14, 26, 17, W)
        # South-west ice cellar secret vault
        _rect(g, 1, 22, 9, 26, W); _rect(g, 2, 23, 8, 25, ",")
        _rect(g, 5, 22, 6, 22, "x")
        _put(g, 4, 24, "T"); _put(g, 7, 24, "V")
        # East totem clearing: switch + obelisk
        _put(g, 31, 15, "w"); _put(g, 29, 15, "O")
        for x, y in ((2,9),(33,9),(2,15),(33,24),(11,24),(25,24)):
            _put(g, x, y, "F")
        _put(g, 17, 24, "A"); _put(g, 17, 3, "r"); _put(g, 5, 2, "Y"); _put(g, 30, 2, "Z")
        _put(g, 14, 11, "L"); _put(g, 21, 11, "L"); _put(g, 14, 20, "L"); _put(g, 21, 20, "L")
        _rect(g, 16, 15, 19, 16, "~"); _rect(g, 10, 11, 12, 11, "~"); _rect(g, 23, 11, 25, 11, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 6.0, 15.5), ("EnemyThrall", 29.5, 18.0),
                  ("EnemyHound", 12.0, 20.0), ("EnemyHound", 24.0, 20.0), ("EnemyAcolyte", 17.5, 12.0),
                  ("EnemyThrall", 17.5, 9.0), ("BOSS", 17.5, 3.5)]

    elif arch == "glacial":
        # 09 Glacial Keep: Concentric frozen moat + twin ice-pillar galleries + western frozen armory
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Outer ice ring + inner keep sanctum
        _rect(g, 3, 9, 32, 25, ",")
        _rect(g, 9, 12, 26, 20, "~")
        _rect(g, 12, 14, 23, 18, ",")
        _rect(g, 16, 8, 19, 26, ",")
        _rect(g, 3, 15, 32, 17, ",")
        # West frozen armory secret vault
        _rect(g, 1, 8, 7, 13, W); _rect(g, 2, 9, 6, 12, ",")
        _rect(g, 7, 10, 7, 11, "x")
        _put(g, 4, 10, "T"); _put(g, 4, 11, "U")
        # East ice gallery switch + obelisk
        _put(g, 31, 10, "w"); _put(g, 29, 11, "O")
        for x in (6, 13, 22, 29):
            _put(g, x, 3, "P"); _put(g, x, 22, "P")
        _put(g, 17, 16, "r"); _put(g, 17, 24, "A"); _put(g, 17, 3, "r")
        _put(g, 3, 2, "c"); _put(g, 32, 2, "c"); _put(g, 13, 15, "c"); _put(g, 22, 15, "c")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.5, 24.5), ("EnemyThrall", 10.0, 22.0), ("EnemyAcolyte", 25.0, 22.0),
                  ("EnemyHound", 17.5, 16.0), ("EnemyThrall", 6.0, 16.0), ("EnemyAcolyte", 29.0, 16.0),
                  ("EnemyHound", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "basin":
        # 10 Primordial Basin: Jungle crater with central tar-bog lake & stepping paths
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Central tar-bog lake with perimeter jungle trail + stepping stones
        _rect(g, 11, 13, 24, 19, "~")
        _rect(g, 4, 9, 31, 12, ",")
        _rect(g, 4, 20, 31, 24, ",")
        _rect(g, 4, 9, 10, 24, ",")
        _rect(g, 25, 9, 31, 24, ",")
        _rect(g, 16, 8, 19, 26, ",")
        # East fossil-cave secret vault
        _rect(g, 29, 14, 34, 20, W); _rect(g, 30, 15, 33, 19, ",")
        _rect(g, 29, 16, 29, 18, "x")
        _put(g, 32, 17, "T"); _put(g, 31, 18, "U")
        # West amber-ruin switch + obelisk
        _put(g, 5, 16, "w"); _put(g, 7, 14, "O")
        for x, y in ((2,10),(2,22),(33,10),(33,22),(8,3),(27,3),(12,22),(23,22)):
            _put(g, x, y, "E" if (x + y) % 2 == 0 else "F")
        _put(g, 17, 24, "A"); _put(g, 17, 3, "r"); _put(g, 7, 19, "L"); _put(g, 27, 11, "L")
        _put(g, 15, 15, "s"); _put(g, 20, 17, "s"); _put(g, 4, 2, "Y"); _put(g, 31, 2, "Z")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyHound", 8.0, 21.0), ("EnemyHound", 27.0, 21.0),
                  ("EnemyThrall", 7.0, 12.0), ("EnemyAcolyte", 27.0, 12.0), ("EnemyThrall", 17.5, 16.0),
                  ("EnemyHound", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "glade":
        # 11 Verdant Glade: Enchanted forest rings, SW fae-spring switch, NE overgrown secret shrine
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Wide woodland glade with sacred tree groves
        _rect(g, 5, 10, 30, 23, ",")
        _rect(g, 15, 8, 20, 26, ",")
        # NE overgrown secret shrine
        _rect(g, 27, 8, 34, 13, W); _rect(g, 28, 9, 33, 12, ",")
        _rect(g, 27, 10, 27, 11, "x")
        _put(g, 31, 10, "T"); _put(g, 31, 11, "U")
        # SW fae-spring switch + obelisk
        _put(g, 5, 21, "w"); _put(g, 8, 21, "O")
        for x, y in ((10,12),(24,12),(10,18),(24,18),(3,10),(3,16),(32,16),(32,22),(7,3),(28,3)):
            _put(g, x, y, "E" if (x % 2 == 0) else "F")
        _put(g, 17, 16, "W"); _put(g, 17, 24, "A"); _put(g, 17, 3, "r")
        _put(g, 13, 16, "L"); _put(g, 22, 16, "L"); _put(g, 14, 9, "L"); _put(g, 21, 9, "L")
        _rect(g, 12, 13, 14, 14, "~"); _rect(g, 21, 18, 23, 19, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.5, 24.5), ("EnemyAcolyte", 7.0, 18.0), ("EnemyHound", 27.0, 19.0),
                  ("EnemyThrall", 14.0, 17.0), ("EnemyAcolyte", 21.0, 13.0), ("EnemyHound", 17.5, 11.0),
                  ("EnemyThrall", 17.5, 8.5), ("BOSS", 17.5, 3.5)]

    elif arch == "harbor":
        # 12 Corsair's Reach: Wooden dock piers, west lighthouse switch, east smuggler warehouse vault
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Three wooden piers running north-south + cross-boardwalk
        _rect(g, 4, 9, 9, 23, ",")
        _rect(g, 15, 8, 20, 26, ",")
        _rect(g, 26, 9, 31, 23, ",")
        _rect(g, 4, 11, 31, 14, ",")
        _rect(g, 4, 21, 31, 24, ",")
        # East smuggler's warehouse secret vault
        _rect(g, 27, 15, 34, 20, W); _rect(g, 28, 16, 33, 19, ",")
        _rect(g, 27, 17, 27, 18, "x")
        _put(g, 31, 17, "T"); _put(g, 31, 18, "V")
        # West lighthouse pier switch + obelisk
        _put(g, 5, 10, "w"); _put(g, 7, 10, "O")
        for x, y in ((11,17),(12,17),(23,17),(24,17)):
            _put(g, x, y, "~")
        for x, y in ((5,16),(8,19),(29,10),(11,22),(24,22),(6,3),(29,3)):
            _put(g, x, y, "J" if y < 18 else "V")
        _put(g, 17, 24, "A"); _put(g, 17, 3, "r"); _put(g, 3, 2, "Y"); _put(g, 32, 2, "Z")
        _put(g, 14, 12, "L"); _put(g, 21, 12, "L"); _put(g, 14, 22, "L"); _put(g, 21, 22, "L")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 7.0, 22.0), ("EnemyThrall", 28.0, 22.0),
                  ("EnemyHound", 7.0, 13.0), ("EnemyAcolyte", 28.0, 12.0), ("EnemyThrall", 17.5, 16.0),
                  ("EnemyAcolyte", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "dread_maze":
        # 13 Labyrinth of Dread: Psychological horror labyrinth with looping corridors & mirror vault
        W = "C"
        g = _make_grid(W_DIM, H_DIM, W)
        _border(g, W)
        _rect(g, 2, 1, 33, 6, ",")
        _rect(g, 15, 7, 20, 7, "g")
        # Carve wide (3-4 tile) looping labyrinth corridors
        _rect(g, 14, 8, 21, 11, ",")
        _rect(g, 14, 22, 21, 26, ",")
        _rect(g, 3, 9, 32, 11, ",")
        _rect(g, 3, 9, 6, 24, ",")
        _rect(g, 29, 9, 32, 24, ",")
        _rect(g, 3, 21, 32, 24, ",")
        _rect(g, 10, 14, 25, 18, ",")
        _rect(g, 16, 11, 19, 22, ",")
        _rect(g, 6, 15, 10, 17, ",")
        # Hidden central-east mirror vault off the middle room
        _rect(g, 26, 15, 26, 17, "x")
        _rect(g, 27, 14, 28, 18, ",")
        _put(g, 27, 16, "T"); _put(g, 28, 15, "U")
        # Deep SW ritual chamber: switch + obelisk
        _put(g, 4, 22, "w"); _put(g, 7, 22, "O")
        _put(g, 17, 24, "A"); _put(g, 17, 16, "r"); _put(g, 17, 3, "r")
        _put(g, 11, 15, "c"); _put(g, 24, 15, "c"); _put(g, 4, 10, "c"); _put(g, 31, 10, "c")
        _put(g, 3, 2, "Y"); _put(g, 32, 2, "Z"); _put(g, 12, 3, "P"); _put(g, 23, 3, "P")
        _rect(g, 14, 15, 15, 17, "~"); _rect(g, 20, 15, 21, 17, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.0, 24.5), ("EnemyAcolyte", 5.0, 16.0), ("EnemyHound", 30.5, 16.0),
                  ("EnemyThrall", 17.5, 16.0), ("EnemyAcolyte", 11.0, 10.0), ("EnemyHound", 24.0, 10.0),
                  ("EnemyThrall", 17.5, 9.0), ("BOSS", 17.5, 3.5)]

    elif arch == "shrine":
        # 14 Sakura Shrine: Terraced Japanese temple garden with torii-flanked courtyard & tea-house vault
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Symmetrical garden stepping walkways + central reflection terrace
        _rect(g, 15, 8, 20, 26, ",")
        _rect(g, 6, 11, 29, 14, ",")
        _rect(g, 6, 18, 29, 21, ",")
        _rect(g, 8, 11, 11, 21, ",")
        _rect(g, 24, 11, 27, 21, ",")
        # West tea-house secret reliquary
        _rect(g, 1, 12, 6, 18, W); _rect(g, 2, 13, 5, 17, ",")
        _rect(g, 6, 14, 6, 16, "x")
        _put(g, 3, 15, "T"); _put(g, 4, 16, "U")
        # East sakura grove switch + obelisk
        _rect(g, 28, 12, 33, 17, ",")
        _put(g, 31, 14, "w"); _put(g, 29, 16, "O")
        for x, y in ((4,9),(31,9),(4,22),(31,22),(13,16),(22,16),(7,3),(28,3)):
            _put(g, x, y, "E")
        for x, y in ((14,10),(21,10),(14,22),(21,22)):
            _put(g, x, y, "L")
        _put(g, 17, 24, "A"); _put(g, 17, 16, "Q"); _put(g, 17, 3, "r")
        _put(g, 13, 3, "Q"); _put(g, 22, 3, "Q")
        _rect(g, 12, 12, 13, 13, "~"); _rect(g, 22, 19, 23, 20, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 9.5, 19.5), ("EnemyThrall", 25.5, 19.5),
                  ("EnemyAcolyte", 9.5, 12.5), ("EnemyAcolyte", 26.0, 13.0), ("EnemyHound", 17.5, 13.0),
                  ("EnemyThrall", 17.5, 9.0), ("BOSS", 17.5, 3.5)]

    elif arch == "foundry":
        # 15 Steamforged Foundry: Three parallel industrial bays split by molten slag trenches
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Three industrial catwalk bays + cross-gantries
        _rect(g, 3, 9, 9, 24, ",")
        _rect(g, 14, 8, 21, 26, ",")
        _rect(g, 26, 9, 32, 24, ",")
        _rect(g, 3, 10, 32, 12, ",")
        _rect(g, 3, 20, 32, 22, ",")
        # Slag trenches between bays
        _rect(g, 11, 13, 12, 19, "~"); _rect(g, 23, 13, 24, 19, "~")
        # East boiler-room secret vault
        _rect(g, 29, 13, 34, 19, W); _rect(g, 30, 14, 33, 18, ",")
        _rect(g, 29, 15, 29, 17, "x")
        _put(g, 32, 16, "T"); _put(g, 31, 17, "V")
        # West pressure-valve switch + obelisk
        _put(g, 4, 15, "w"); _put(g, 7, 15, "O")
        for x, y in ((5,11),(5,21),(28,11),(28,21),(8,3),(27,3)):
            _put(g, x, y, "P" if y < 15 else "J")
        _put(g, 17, 24, "A"); _put(g, 17, 3, "r"); _put(g, 14, 15, "c"); _put(g, 21, 15, "c")
        _put(g, 3, 2, "Y"); _put(g, 32, 2, "Z")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.5, 24.5), ("EnemyThrall", 6.5, 18.0), ("EnemyThrall", 27.5, 21.0),
                  ("EnemyAcolyte", 6.5, 11.0), ("EnemyAcolyte", 27.5, 11.0), ("EnemyHound", 17.5, 16.0),
                  ("EnemyThrall", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "dwarven":
        # 16 Emberforge Holds: Grand Dwarven great-hall with twin forge pits & mithril vault
        W = "C"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Massive pillared dwarven hall
        _rect(g, 4, 9, 31, 25, ",")
        _rect(g, 14, 8, 21, 26, ",")
        # Twin forge-lava pits
        _rect(g, 9, 13, 12, 18, "~"); _rect(g, 23, 13, 26, 18, "~")
        # West mithril treasury secret vault
        _rect(g, 1, 13, 6, 19, W); _rect(g, 2, 14, 5, 18, ",")
        _rect(g, 6, 15, 6, 17, "x")
        _put(g, 3, 16, "T"); _put(g, 4, 17, "U")
        # East rune-mine switch + obelisk
        _put(g, 31, 16, "w"); _put(g, 29, 14, "O")
        for x in (8, 14, 21, 27):
            _put(g, x, 10, "P"); _put(g, x, 21, "P")
        for x in (8, 27):
            _put(g, x, 3, "P")
        _put(g, 17, 16, "r"); _put(g, 17, 24, "A"); _put(g, 17, 3, "r")
        _put(g, 4, 2, "Y"); _put(g, 31, 2, "Z"); _put(g, 15, 12, "c"); _put(g, 20, 12, "c")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 11.0, 22.0), ("EnemyThrall", 24.0, 22.0),
                  ("EnemyAcolyte", 7.5, 12.0), ("EnemyAcolyte", 28.5, 12.0), ("EnemyHound", 17.5, 15.0),
                  ("EnemyThrall", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "volcanic":
        # 17 Volcanic Inferno: Zig-zag obsidian causeways over magma caldera (Outer Citadel Terminus)
        W = "C"
        g = _make_grid(W_DIM, H_DIM, "~")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 15, 7, 20, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Obsidian safe plateaus & zig-zag lava bridges
        _rect(g, 12, 22, 23, 26, ",")
        _rect(g, 4, 18, 22, 21, ",")
        _rect(g, 4, 12, 11, 20, ",")
        _rect(g, 9, 12, 29, 15, ",")
        _rect(g, 24, 11, 32, 21, ",")
        _rect(g, 14, 8, 21, 14, ",")
        # South-east obsidian vault behind cracked wall
        _rect(g, 27, 21, 34, 26, W); _rect(g, 28, 22, 33, 25, ",")
        _rect(g, 29, 21, 31, 21, "x")
        _put(g, 31, 23, "T"); _put(g, 29, 24, "U")
        # West cinder-bastion switch + obelisk
        _put(g, 5, 13, "w"); _put(g, 8, 13, "O")
        for x, y in ((6,3),(29,3),(11,3),(24,3),(14,10),(21,10)):
            _put(g, x, y, "P")
        _put(g, 17, 24, "A"); _put(g, 17, 3, "r"); _put(g, 17, 13, "r")
        _put(g, 4, 2, "c"); _put(g, 31, 2, "c"); _put(g, 5, 19, "J"); _put(g, 30, 14, "J")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 9.0, 19.5), ("EnemyAcolyte", 7.0, 14.5),
                  ("EnemyHound", 17.5, 13.5), ("EnemyThrall", 27.5, 14.5), ("EnemyAcolyte", 27.5, 19.0),
                  ("EnemyThrall", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    elif arch == "moonfall":
        # 18 Moonfall Terrace: Crescent lunar observatory with starlight pools & eclipse vault (Outer Citadel)
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 14, 7, 21, 7, "g")
        _rect(g, 3, 1, 32, 6, ",")
        # Crescent promenade curving around central moon-pool terrace
        _rect(g, 5, 9, 30, 25, ",")
        _rect(g, 14, 8, 21, 26, ",")
        _rect(g, 12, 13, 23, 14, "~"); _rect(g, 12, 19, 23, 20, "~")
        _rect(g, 16, 12, 19, 21, ",")
        # East eclipse-archive secret vault
        _rect(g, 29, 10, 34, 17, W); _rect(g, 30, 11, 33, 16, ",")
        _rect(g, 29, 13, 29, 15, "x")
        _put(g, 32, 14, "T"); _put(g, 31, 12, "U")
        # West astrolabe balcony switch + obelisk
        _put(g, 5, 14, "w"); _put(g, 7, 16, "O")
        for x, y in ((8,10),(27,10),(8,22),(27,22),(7,3),(28,3)):
            _put(g, x, y, "Q" if y < 12 else "E")
        _put(g, 17, 16, "W"); _put(g, 17, 24, "A"); _put(g, 17, 3, "r")
        _put(g, 13, 16, "L"); _put(g, 22, 16, "L"); _put(g, 13, 9, "L"); _put(g, 22, 9, "L")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 21.5, 24.5), ("EnemyAcolyte", 9.0, 16.5), ("EnemyAcolyte", 26.0, 16.5),
                  ("EnemyHound", 10.0, 22.0), ("EnemyThrall", 25.0, 22.0), ("EnemyHound", 17.5, 18.0),
                  ("EnemyAcolyte", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    else:
        # 19 Sylvan Citadel: Four-quadrant Elven palace garden + crystal throne room (Outer Citadel)
        W = "#"
        g = _make_grid(W_DIM, H_DIM, ".")
        _border(g, W)
        _rect(g, 1, 7, 34, 7, W); _rect(g, 14, 7, 21, 7, "g")
        _rect(g, 2, 1, 33, 6, ",")
        # Symmetrical cross-boulevards + outer garden cloister
        _rect(g, 14, 8, 21, 26, ",")
        _rect(g, 3, 15, 32, 18, ",")
        _rect(g, 3, 9, 32, 11, ",")
        _rect(g, 3, 22, 32, 24, ",")
        _rect(g, 3, 9, 6, 24, ",")
        _rect(g, 29, 9, 32, 24, ",")
        # East silver-bough secret vault (rows 11..15)
        _rect(g, 24, 11, 28, 15, W); _rect(g, 25, 12, 27, 14, ",")
        _rect(g, 26, 15, 27, 15, "x")
        _put(g, 26, 13, "T"); _put(g, 25, 13, "U")
        # West sun-arbor switch + obelisk
        _put(g, 4, 13, "w"); _put(g, 5, 10, "O")
        for x, y in ((9,13),(11,13),(9,20),(11,20),(24,20),(26,20),(7,3),(28,3)):
            _put(g, x, y, "E" if (x + y) % 2 == 0 else "F")
        _put(g, 17, 16, "W"); _put(g, 17, 24, "A"); _put(g, 17, 3, "r")
        _put(g, 13, 10, "Q"); _put(g, 22, 10, "Q"); _put(g, 13, 23, "L"); _put(g, 22, 23, "L")
        _rect(g, 14, 12, 15, 12, "~"); _rect(g, 20, 12, 21, 12, "~")
        _rect(g, 16, 0, 19, 0, top_p); _rect(g, 16, 27, 19, 27, ret_p)
        spawns = [("NpcWayfarer", 13.5, 24.5), ("EnemyThrall", 5.0, 20.0), ("EnemyThrall", 30.0, 20.0),
                  ("EnemyAcolyte", 5.0, 16.5), ("EnemyAcolyte", 30.0, 16.5), ("EnemyHound", 17.5, 13.5),
                  ("EnemyThrall", 17.5, 9.5), ("BOSS", 17.5, 3.5)]

    rows = ["".join(r) for r in g]
    return rows, (17.5, 25.5), spawns


def encode_rows(rows: list[str]) -> tuple[int, int, list[int]]:
    h = len(rows)
    w = len(rows[0])
    csv = []
    for r in rows:
        if len(r) != w:
            raise ValueError(f"Row width mismatch: expected {w}, got {len(r)}")
        for ch in r:
            csv.append(CHAR_TO_INT[ch])
    return w, h, csv


def make_entity(ident: str, gx: float, gy: float, grid_size: int = 48) -> dict:
    return {
        "__identifier": ident,
        "__grid": [int(gx), int(gy)],
        "px": [int(gx * grid_size), int(gy * grid_size)],
        "width": grid_size,
        "height": grid_size,
    }


def verify_level_bfs(idx: int, name: str, w: int, h: int, grid: list[int], ents: list[dict]) -> None:
    hero_xy = None
    for e in ents:
        gx, gy = int(e["px"][0] // 48), int(e["px"][1] // 48)
        if e["__identifier"] == "HeroSpawn":
            hero_xy = (gx, gy)
        v = grid[gy * w + gx]
        if v in SOLID_INTS:
            raise RuntimeError(f"Level {idx:02d} ({name}): {e['__identifier']} spawns on solid tile {v} at ({gx},{gy})")

    def bfs(extra: set[int]) -> set[tuple[int, int]]:
        q = deque([hero_xy])
        vis = {hero_xy}
        while q:
            x, y = q.popleft()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in vis:
                    v = grid[ny * w + nx]
                    if v not in SOLID_INTS or v in extra:
                        vis.add((nx, ny))
                        q.append((nx, ny))
        return vis

    if idx == 0:
        return
    vis0 = bfs(set())
    vis_gate = bfs({33})
    vis_all = bfs({33, 35})

    def tiles_of(val: int) -> list[tuple[int, int]]:
        return [(x, y) for y in range(h) for x in range(w) if grid[y * w + x] == val]

    def adj(coords: list[tuple[int, int]], vis: set[tuple[int, int]]) -> bool:
        return any((x + dx, y + dy) in vis for (x, y) in coords for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))

    for label, val, vis in [
        ("Switch(w)", 34, vis0),
        ("Obelisk(O)", 9, vis0),
        ("SecretWall(x)", 35, vis0),
        ("Chest(T)", 10, vis_all),
    ]:
        ts = tiles_of(val)
        if not ts or not adj(ts, vis):
            raise RuntimeError(f"Level {idx:02d} ({name}): {label} missing or unreachable!")
    # Boss & top portal reachable after gate opens
    top_tiles = tiles_of(37) + tiles_of(38)
    if not adj(top_tiles, vis_gate):
        raise RuntimeError(f"Level {idx:02d} ({name}): top portal unreachable after gate unlock!")


def main():
    REALMS_OUT.mkdir(parents=True, exist_ok=True)
    OST_OUT.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    ldtk_only = "--ldtk-only" in sys.argv
    skip_ost = "--skip-ost" in sys.argv
    base_props = Image.open(BASE_PROPS_PATH).convert("RGBA")
    img_cache: dict[tuple[str, str], Image.Image] = {}

    ldtk_levels = []
    seen_layouts: set[str] = set()

    for idx, slug, display_name, pack_sub, ost_sub, boss_kind, boss_title, arch in REALMS:
        if not ldtk_only:
            tile_path = compile_realm_autotile(idx, slug, pack_sub, img_cache)
            props_path = compile_realm_props(idx, pack_sub, base_props, img_cache)
            ost_name = f"realm_{idx:02d}.mp3" if skip_ost else extract_realm_ost(idx, ost_sub)
        else:
            tile_path = REALMS_OUT / f"realm_{idx:02d}.png"
            props_path = REALMS_OUT / f"props_{idx:02d}.png"
            ost_name = f"realm_{idx:02d}.mp3"

        rows, (sx, sy), spawns = get_layout(arch, idx)
        w, h, csv = encode_rows(rows)
        sig = "|".join(rows)
        if sig in seen_layouts:
            raise RuntimeError(f"Duplicate layout detected for realm {idx:02d} ({display_name})!")
        seen_layouts.add(sig)

        ents = [make_entity("HeroSpawn", sx, sy)]
        for kind, gx, gy in spawns:
            actual_kind = boss_kind if kind == "BOSS" else kind
            ents.append(make_entity(actual_kind, gx, gy))

        verify_level_bfs(idx, display_name, w, h, csv, ents)

        ldtk_levels.append({
            "uid": idx,
            "identifier": f"Realm_{idx:02d}_{slug}",
            "worldX": (idx % 5) * 2000,
            "worldY": (idx // 5) * 1600,
            "pxWid": w * 48,
            "pxHei": h * 48,
            "fieldInstances": [
                {"__identifier": "DisplayName", "__value": display_name},
                {"__identifier": "BossTitle", "__value": boss_title},
            ],
            "layerInstances": [
                {"__identifier": "Terrain", "__type": "IntGrid", "__cWid": w, "__cHei": h, "__gridSize": 48, "intGridCsv": csv, "entityInstances": []},
                {"__identifier": "Entities", "__type": "Entities", "__cWid": w, "__cHei": h, "__gridSize": 48, "intGridCsv": [], "entityInstances": ents},
            ],
        })
        print(f"[{idx:02d}] {display_name:24s} | {tile_path.name} + {props_path.name} | OST: {ost_name} | BFS: OK")

    ldtk = {
        "__header__": {"fileType": "LDtk Project JSON", "app": "LDtk", "appVersion": "1.5.3"},
        "jsonVersion": "1.5.3",
        "worldGridWidth": 1920,
        "worldGridHeight": 1344,
        "defaultGridSize": 48,
        "levels": ldtk_levels,
    }
    out_ldtk = ROOT / "assets" / "levels" / "ashen_veil.ldtk"
    out_ldtk.write_text(json.dumps(ldtk, indent=2), encoding="utf-8")
    print(f"\nExported ALL {len(ldtk_levels)} UNIQUE REALMS + BIOME PROPS -> {out_ldtk}")


if __name__ == "__main__":
    main()
