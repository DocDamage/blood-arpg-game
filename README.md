# Ashen Veil

A top-down dark-fantasy action RPG written in **Blood**, powered by **raylib** (2D rendering with normal-map/emissive lighting, audio, gamepad support) and **flecs** (ECS).

## Features

- **10 distinct weapon movesets** (Sword, Greatsword, Daggers, Spear, Warhammer, Scythe, Bow, Staff, Whip, Gauntlets) with 8-direction aiming/attacks, L/H branching combos, Lv.1-3 charged attacks, launchers/aerials/ground slams, wall slams, perfect-dodge slow-mo, staggered executions, swept weapon trails, hit-stop, shake/rumble, and destructible props
- **Signature dual-hero combat system** with tag attacks, companion assist attacks (`F`), lethal rescue counters, combo transfers, 5 cross-hero combined spells, Bond Ranks 1-5, and pairing-specific choreographed Dual Ultimates
- **8-direction character rendering & living environments**: SpriteKiln 8-dir hero atlases with normal & emissive maps, 16 dynamic lights, 180s day/night cycle, biome weather, swaying grass/foliage, water ripples, directional shadows, and foreground prop occlusion fade
- **Dark-fantasy HUD & menus**: gothic ornate gauges, hero portraits, vertical Resonance conduit, contextual floating prompts, hold-to-open radial ability wheel, toggleable `[H]` controls reference card, aged Parchment World Atlas (with Corrupted Realms toggle), and animated Bestiary Specimen Chamber
- **Living Ashen Sanctuary** with 11 interactive town stations (Blacksmith Forge, Training Arena, Fishing Pond, Ashen Tankard Tavern, Adventurers' Guild, Alchemist Garden, Church & Shrine, Monster Lab, Player Cottage, Familiar Sanctuary, Underground Black Market), day/night NPC schedules, affinity, and 5 Town Restoration tiers
- **Deep enemy ecosystem & 3-phase bosses**: patrols, sleeping ambushes, sound investigation, shield bearers, flanking hounds, retreating healers, morale flee, rival factions, 5 elite mutations, and bosses with destructible armor, severable limbs, transformations, and unique boss weapons
- **Metroidvania traversal (11 abilities)** including Double Jump, Air Dash, Veil Gliding, Grappling Hook, Boulder Break, Wall Climb, Swim & Dive, Spirit Walk, Shadow Blink, Time Field, and Creature Morph
- **20 mechanically unique realms** (`assets/levels/ashen_veil.ldtk`) with per-realm mechanics & `[G]` actions (plus Corrupted Realm variants) and a procedural endless crypt with A* pathfinding
- **Deep character builds (`[B]`)**: 10-weapon mastery trees, 4 skill tree branches (`Warfare`, `Bastion`, `Arcana`, `Veilcraft`), socketable runes, legendary ability modifiers, `+5` weapon evolution, and Tier-3 / hidden / NG+ promotions
- **Story Chronicle (`[N]`) & replayability**: Beneath-One awakening meter, companion pact questline, live party banter, environmental lore, moral choices that physically shift the Sanctuary, and 3 distinct endings
- **Endgame Veil Gate (`[F2]`) & 120 FPS performance**: 4-wave Boss Rush Gauntlet culminating in secret superboss *The Crownless Beneath-One*, 4 Veil Mutators, `128px` spatial partitioning, object pool budget guards, 120 FPS default target, and `[F3]` live performance profiler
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
| Heavy / Charge Attack (Lv.1-3) | `U` / `RMB` | `LT` / `L2` | `RT` / `R2` |
| Skill / Hold Radial Wheel | `K` | `RT` (hold) | `Y` (hold) |
| Guard / Parry | `Shift` | `LB` / `L1` | `LB` / `L1` |
| Dodge / Air Dash | `Space` | `B` / `Circle` | `B` / `Circle` |
| Interact / Execute Staggered | `E` | `Y` / `Triangle` | `A` / `Cross` |
| Companion Assist | F | LB + X | L1 + Square |
| Tag Attack & Swap Hero | `Tab` / `Q` | `A` / `Cross` | `RB` / `R1` |
| Solo / Dual Ultimate | `R` | `LB + RB` / `L1 + R1` | `LB + RB` / `L1 + R1` |
| Summon Familiar | `L` | `X` / `Square` | `LT` / `L2` |
| Jump / Double Jump / Glide | Z | LB + D-pad Up | L1 + D-pad Up |
| Cycle / Use Veil Relic | C / V | LB + D-pad Left / Right | L1 + D-pad Left / Right |
| Realm Mechanic Action | G | LB + D-pad Down | L1 + D-pad Down |
| Builds & Mastery Sheet | `B` | — | — |
| Story Chronicle & Decisions | `N` | — | — |
| Toggle Controls Reference | `H` | — | — |
| Lock-On | `MMB` | `R3` | `R3` |
| Quick Map | `M` | `View` / `Touchpad` | `View` / `Touchpad` |
| Endless Crypt | `P` | `L3` | `L3` |
| Pause Menu | `Esc` | `Start` / `Options` | `Start` / `Options` |
| Endgame Veil Gate | `F2` | — | — |
| Performance Profiler | `F3` | — | — |
| Toggle Fullscreen | `F11` | — | — |

## Sunken Cloister

Head west from Cathedral Crossing and follow the Ossuary north to the rune in the Bellkeeper’s Tower. It opens the central gate. A heavy strike can break into the eastern Reliquary separately. The bell becomes available nine seconds into its twelve-second cycle. Strike it near enemies to launch them and immediately tag your partner.

Run python scripts/check_cloister.py to verify both routes and every encounter placement.

The item sheet uses 64-pixel cells drawn from Magic Forest, Pirate Harbor, Ancient Greek Mythology, Frostbound Viking Village, Dragon Kingdom, Ultimate Dwarven Kingdom and Moonlight Kingdom. The 128-pixel Sanctuary sheet uses Medieval Village Town, Magic Forest and Frostbound Viking Village. World props use a separate 32-pixel grid. The old generated item sheet is unused.

## Project Structure

- `src/` — 33 modular game source files in Blood (`builds.blood`, `combat.blood`, `combat_ai.blood`, `combat_dual.blood`, `combat_enemies.blood`, `combat_heroes.blood`, `combat_skills.blood`, `combat_weapons.blood`, `combat_weapons_ext.blood`, `config.blood`, `ecs.blood`, `endgame.blood`, `gear.blood`, `ldtk.blood`, `main.blood`, `menus.blood`, `narrative.blood`, `party_gen.blood`, `perf.blood`, `procgen.blood`, `realm_mechanics.blood`, `render.blood`, `render_env.blood`, `render_menus.blood`, `render_sanctuary.blood`, `render_ui.blood`, `rl.blood`, `sanctuary.blood`, `saves.blood`, `spawning.blood`, `traversal.blood`, `types.blood`, `world.blood`)
- `csrc/` — Native C FFI bridges for raylib (`rl_bridge.c`) and flecs (`ecs_bridge.c`)
- `vendor/` — Vendored C dependencies (`raylib`, `flecs`)
- `sprites/` — Exported 8-direction hero sprite atlases (and 4-direction NPC/enemy atlases), JSON metadata, normal maps, and emissive maps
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
