"""Rebuild Ashen Veil's native character and wall atlases from the supplied packs.
Run from the project root on Windows with g++, Python 3.10+ and ffmpeg.
The shipped cast manifest pins IDs even if new folders are added.
"""
from pathlib import Path
import csv,zipfile,subprocess,tempfile,shutil,io,sys
root=Path.cwd()
def run(*args):
 subprocess.run(args,check=True,cwd=work)
def unpack(path,data):
 if path.suffix.lower()=='.zip':
  with zipfile.ZipFile(io.BytesIO(data)) as z:
   for m in z.infolist():
    if not m.is_dir():unpack(path.with_suffix('')/m.filename,z.read(m))
 else:
  if not path.resolve().is_relative_to(work): raise ValueError(path)
  path.parent.mkdir(exist_ok=True,parents=True)
  path.write_bytes(data)
with tempfile.TemporaryDirectory() as temp:
 work=Path(temp)
 for d in ['assets/ui','assets/cast','poses']:(work/d).mkdir(parents=True)
 shutil.copyfile(root/'raylib.dll',work/'raylib.dll')
 base=root/'downloads/NPCs and Enemies'
 for p in base.rglob('*'):
  if p.is_file():unpack(work/'cast'/p.relative_to(base),p.read_bytes())
 for r in csv.DictReader(open(root/'assets/cast/Company.csv',encoding='utf8')):
  i=int(r['ID'])
  for d,name in enumerate('south south-east east north-east north north-west west south-west'.split()):
   p=work/r['Source']/(name+'.png')
   output=work/'poses'/f'{8*i+d}.png'
   if (i,d)==(110,2) and not p.exists():
    run('ffmpeg','-loglevel','error','-i',next((work/'cast').rglob('*DYNAMITE_BILL_showcase.gif')),'-vf',r'select=eq(n\,2),scale=92:92:flags=neighbor','-frames:v','1',output)
   else:shutil.copyfile(p,output)
 for i,archive,entry in csv.reader(open(root/'scripts/wall_sources.csv',encoding='utf8')):
  with zipfile.ZipFile(root/'downloads'/archive) as z:(work/f'wall{i}.png').write_bytes(z.read(entry))
 shutil.copyfile(root/'assets/ui/pack_items.png',work/'assets/ui/pack_items.png')
 for target in ['cast','walls','bosses']:
  run('g++','-O3','-I'+str(root/'vendor/raylib/include'),root/'scripts'/f'pack_{target}.cpp','raylib.dll','-o','baker.exe')
  run(work/'baker.exe','0','252')
 for p in (work/'assets').rglob('*.png'):shutil.copyfile(p,root/p.relative_to(work))
