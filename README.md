# Ashen Veil

A top-down dark-fantasy action RPG written in **Blood**, powered by **raylib** (2D rendering with normal-map/emissive lighting, audio, gamepad support) and **flecs** (ECS).

## Features

- **Dual-hero party system** with class/subjob/promotion branches, companion stances, and instant hero swapping
- **20 handcrafted realms** (`assets/levels/ashen_veil.ldtk`) plus a procedural endless crypt with A* pathfinding
- **Action combat** with light/heavy attacks, class arts, resonance ultimates, poise breaks, parrying, dodge rolls, and status effects
- **2D normal-mapped & emissive sprite lighting** via a custom raylib fragment shader (`csrc/rl_bridge.c`)
- **Accessibility & QOL options**: colorblind palettes, high-contrast mode, text scaling, reduced motion, configurable combat speed & parry windows, auto-target assist, visual sound cues, and Xbox/PlayStation/Keyboard glyph modes

## Prerequisites

- **Blood toolchain** (`blood` CLI on `PATH`)
- **Windows x64** with a C compiler toolchain supported by `blood` (links `csrc/rl_bridge.c`, `csrc/ecs_bridge.c`, `vendor/flecs/flecs.c`, and `vendor/raylib`)
- *(Optional, for regenerating sprites/tiles)* Python 3.10+ with [SpriteKiln](https://github.com/LucasJRamos/spritekiln)

## Build, Test, and Run

```powershell
# Type-check the project
blood check

# Run unit tests
blood test

# Build native Windows x64 executable
blood build ashen_veil.main --release -o ashen_veil.exe

# Copy raylib.dll next to the executable (first time) and launch
Copy-Item vendor\raylib\lib\raylib.dll .\raylib.dll
.\ashen_veil.exe
```

### Packaging a Standalone Release

```powershell
.\scripts\package_release.ps1
```

Runs `blood check`, `blood test`, builds `ashen_veil.exe` in release mode, and packages `dist\AshenVeil-win64.zip` with `raylib.dll`, `sprites/`, and `assets/`.

## Controls

| Action | Keyboard / Mouse | Gamepad (Souls Triggers) | Gamepad (Classic Face) |
| --- | --- | --- | --- |
| Move | `W A S D` | Left Stick | Left Stick |
| Light Attack | `J` / `LMB` | `RB` / `R1` | `X` / `Square` |
| Skill / Heavy Art | `K` / `RMB` | `RT` / `R2` | `Y` / `Triangle` |
| Guard / Parry | `Shift` | `LB` / `L1` | `LB` / `L1` |
| Dodge | `Space` | `B` / `Circle` | `B` / `Circle` |
| Interact | `E` | `Y` / `Triangle` | `A` / `Cross` |
| Swap Hero | `Tab` | `A` / `Cross` | `RB` / `R1` |
| Summon Familiar | `L` | `X` / `Square` | `LT` / `L2` |
| Resonance Ultimate | `R` | `LB + RB` / `L1 + R1` | `LB + RB` / `L1 + R1` |
| Lock-On | `MMB` | `R3` | `R3` |
| Quick Map | `M` | `View` / `Touchpad` | `View` / `Touchpad` |
| Endless Crypt | `P` | `L3` | `L3` |
| Pause Menu | `Esc` | `Start` / `Options` | `Start` / `Options` |
| Toggle Fullscreen | `F11` | — | — |

## Project Structure

- `src/` — Game source in Blood (`main.blood`, `spawning.blood`, `menus.blood`, `combat.blood`, `combat_skills.blood`, `combat_heroes.blood`, `combat_enemies.blood`, `render.blood`, `world.blood`, `procgen.blood`, `gear.blood`, `party_gen.blood`, `ldtk.blood`, `saves.blood`, `config.blood`, `types.blood`, `rl.blood`, `ecs.blood`)
- `csrc/` — Native C FFI bridges for raylib (`rl_bridge.c`) and flecs (`ecs_bridge.c`)
- `vendor/` — Vendored C dependencies (`raylib`, `flecs`)
- `sprites/` — Exported 4-direction sprite atlases, JSON metadata, normal maps, and emissive maps
- `art/` — SpriteKiln character YAML specs (`art/specs/`) and asset pipeline scripts
- `assets/` — Runtime level data (`ashen_veil.ldtk`), realm tilesets/props, UI font/icons, VFX sheets, SFX, and OST tracks
- `scripts/` — Release packaging script (`package_release.ps1`)

## Third-Party Libraries & Asset Credits

### Code Dependencies
- **[raylib](https://www.raylib.com/)** — zlib/libpng license (`vendor/raylib/`)
- **[flecs](https://github.com/SanderMertens/flecs)** — MIT license (`vendor/flecs/`)
- **[SpriteKiln](https://github.com/LucasJRamos/spritekiln)** — Used during development to author and render character sprites from YAML specs

### Audio, Tileset & VFX Assets
Runtime audio (`assets/audio/`), realm tilesets (`assets/levels/`), and combat VFX (`assets/vfx/`) were curated from third-party asset packs (stored locally outside version control in `downloads/`):

- **Music (`assets/audio/ost/`):** Curated from fantasy RPG soundtrack packs (*Echoes Below*, *Tides of the Damned*, *Aetheria*, *Arcane Chronicles*, *Astral Horizons*, *Celestial Empire*, *Crimson Nocturne*, *Dark Pirate Fantasy*, *Draconic Dominion*, *Emberforge*, *Frozen Echoes*, *Gladiators Legacy*, *Moonfall Kingdom*, *Sakura no Yume*, *Stormreach*, *Sunfire Empire*, *Sylvan Realms*, *The Haunted Manor*, *Tideborn*).
- **Tilesets & Props (`assets/levels/`):** Curated from top-down pixel art megapacks (*Ancient Greek Mythology*, *Crimson Gothic Castle*, *Dungeon*, *Frostbound Viking Village*, *Magic Forest*, *Medieval Village Town*, *Pirate Harbor*, *Psychological Horror Dungeon*, *Sakura Temple*, *Steamforged Industrial*, *Volcanic Inferno Dungeon*, *Moonlight Kingdom*, *Elven Kingdom*, *Abandoned Asylum*, *Creepy Forest*, *Dragon Kingdom*, *Floating Sky Kingdom*, *Frozen Kingdom*, *Jurassic World*, *Ultimate Dwarven Kingdom*).
- **VFX (`assets/vfx/`):** Curated from *Beat 'em Up Combat Effects* / *Combat Effects* 2D Pixel Art VFX packs.
- **SFX (`assets/audio/sfx/`):** Curated from local SFX library packs.

> **Note on licensing:** Please verify the individual license terms of each third-party asset pack before redistributing or publishing commercial builds, and add any required per-author attributions here.
