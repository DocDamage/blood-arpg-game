"""Extract original sheets in a temporary directory, build atlases, then compare against the project.
Run with python scripts/rebuild_slice.py from project root. Requires 7z and PowerShell 7.
"""
import os, json, pathlib, tempfile, subprocess, zipfile, zlib, filecmp
scripts = pathlib.Path(__file__).resolve().parent
root = scripts.parent
sources = json.loads((scripts/'slice_sources.json').read_text())
with tempfile.TemporaryDirectory(dir=os.environ['TEMP']) as wd:
    work = pathlib.Path(wd)
    for name,(archive,member,crc) in sources.items():
        path = work/name
        path.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(root/'downloads'/archive) as pack:
            data=pack.read(member)
            if '%08X'%zlib.crc32(data)!=crc:
                raise ValueError(f'Original changed in {archive}: {member}')
            path.write_bytes(data)
    for pack in (root/'downloads/vfx').glob('*.rar'):
        tag = pack.stem.split("VFX ")[1]
        if tag == "Pack 6":
            continue
        out = work/'effects'/('VFX '+tag)
        subprocess.run(['7z','e','-y',str(pack),'-r','Effect (*.png','-o'+str(out)],check=True)
        for frame in out.glob('*.png'):
            if not frame.read_bytes().startswith(b'\x89PNG'):
                raise ValueError(f'Invalid source frame {frame} ({frame.stat().st_size} bytes)')
    for kind in ('ui','vfx'):
        (work/'assets'/kind).mkdir(parents=True)
    for action in ('items','sanctuary','dungeon','rooms','effects'):
        subprocess.run(['pwsh','-NoProfile','-File',str(scripts/f'pack_{action}.ps1')],cwd=wd,check=True)
    outputs=list((work/'assets').rglob('*.png'))
    mismatches=[p.relative_to(work) for p in outputs if not filecmp.cmp(p,root/p.relative_to(work),shallow=False)]
    if len(outputs)!=10 or mismatches:
        raise ValueError(f'Review {mismatches} ({len(outputs)} outputs)')
    print('All ten shipped sheets match the original pack crops and sequences.')
