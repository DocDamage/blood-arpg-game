"""Curate and extract key SFX from downloads/SFX and OST tracks from downloads/ost
into assets/audio/sfx/ and assets/audio/ost/ for Raylib native audio streaming.
"""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SFX_SRC = ROOT / "downloads" / "SFX"
OST_SRC = ROOT / "downloads" / "ost"
SFX_OUT = ROOT / "assets" / "audio" / "sfx"
OST_OUT = ROOT / "assets" / "audio" / "ost"


def find_first_wav(folder: str, keywords: list[str]) -> Path | None:
    base = SFX_SRC / folder
    if not base.exists():
        return None
    wavs = sorted(base.rglob("*.wav"))
    for kw in keywords:
        for w in wavs:
            if kw.lower() in w.name.lower():
                return w
    return wavs[0] if wavs else None


def extract_sfx() -> dict[str, str]:
    SFX_OUT.mkdir(parents=True, exist_ok=True)
    mapping = {
        "slash.wav": ("UI", ["whoosh_metal", "whoosh", "slash", "swing"]),
        "hit.wav": ("Fight", ["hit_hard", "hit", "impact", "smack", "strike"]),
        "dodge.wav": ("Movements", ["dash", "whoosh", "jump", "step", "run"]),
        "spell.wav": ("Effect", ["magic", "cast", "spell", "whoosh"]),
        "hurt.wav": ("Gore", ["hit", "flesh", "hurt", "blood"]),
        "levelup.wav": ("UI", ["confirm_long", "level", "fanfare", "chime", "success"]),
        "pickup.wav": ("Item", ["coin", "pickup", "gold", "loot", "item"]),
        "boss_roar.wav": ("Creature", ["roar", "long_growl", "growl", "beast"]),
        "ui_click.wav": ("UI", ["basic_navigate", "click", "select", "button", "menu"]),
        "summon.wav": ("Electricity", ["spark", "zap", "charge", "magic"]),
        "parry.wav": ("Metal", ["clang", "parry", "sword", "ring", "clink"]),
        "ceramic.wav": ("Ceramics", ["break", "tile", "shatter"]),
        "chain.wav": ("Chains", ["chain", "metal"]),
        "fire.wav": ("Fire", ["fire", "flame", "burn"]),
        "ice.wav": ("Ice", ["ice", "freeze", "shatter"]),
        "door.wav": ("Doors", ["door", "gate", "open"]),
    }
    copied: dict[str, str] = {}
    for dest_name, (folder, kws) in mapping.items():
        src = find_first_wav(folder, kws)
        if src:
            shutil.copy2(src, SFX_OUT / dest_name)
            copied[dest_name] = str(src.relative_to(SFX_SRC))
    return copied


def extract_ost_track(zip_substr: str, dest_name: str, prefer_keywords: list[str]) -> str | None:
    if not OST_SRC.exists():
        return None
    zips = sorted(OST_SRC.glob("*.zip"))
    target_zip = None
    for z in zips:
        if zip_substr.lower() in z.name.lower():
            target_zip = z
            break
    if not target_zip:
        return None
    with zipfile.ZipFile(target_zip, "r") as zf:
        audio_names = [
            n for n in zf.namelist()
            if not n.endswith("/") and n.lower().endswith((".ogg", ".mp3", ".wav"))
            and "__macosx" not in n.lower()
        ]
        if not audio_names:
            return None
        chosen = None
        for kw in prefer_keywords:
            for n in audio_names:
                if kw.lower() in n.lower():
                    chosen = n
                    break
            if chosen:
                break
        if not chosen:
            # Prefer .ogg or .mp3 over huge .wav if available
            ogg_mp3 = [n for n in audio_names if n.lower().endswith((".ogg", ".mp3"))]
            chosen = ogg_mp3[0] if ogg_mp3 else audio_names[0]
        ext = Path(chosen).suffix.lower()
        out_path = OST_OUT / f"{dest_name}{ext}"
        with zf.open(chosen) as src_f, open(out_path, "wb") as dst_f:
            shutil.copyfileobj(src_f, dst_f)
        return f"{target_zip.name} :: {chosen} -> {out_path.name}"


def main():
    OST_OUT.mkdir(parents=True, exist_ok=True)
    sfx_res = extract_sfx()
    print(f"Extracted {len(sfx_res)} SFX to assets/audio/sfx/:")
    for k, v in sfx_res.items():
        print(f"  {k} <- {v}")

    ost_plan = [
        ("Echoes Below", "hub", ["town", "village", "sanctuary", "calm", "theme", "title", "menu"]),
        ("Haunted Manor", "cloister", ["hall", "manor", "crypt", "dungeon", "dark", "loop"]),
        ("Crimson Nocturne", "boss", ["final boss", "boss", "battle", "combat", "vampire", "blood", "crimson"]),
        ("Arcane Chronicles", "crypt", ["arcane", "dungeon", "mystery", "dark", "tower"]),
        ("Moonfall Kingdom", "marsh", ["moon", "night", "forest", "mist", "twilight"]),
    ]
    print("Extracting OST tracks to assets/audio/ost/:")
    for substr, name, kws in ost_plan:
        res = extract_ost_track(substr, name, kws)
        print(f"  {name}: {res}")


if __name__ == "__main__":
    main()
