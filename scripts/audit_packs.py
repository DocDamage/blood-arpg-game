import csv,zipfile,io,subprocess,zlib,collections,sys,re,tempfile
from pathlib import Path
root=Path(sys.argv[1]).resolve()
dest=Path.cwd()
index=collections.defaultdict(list)
def signature(p):
 c=0
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''): c=zlib.crc32(b,c)
 return p.stat().st_size,c
for p in Path("assets").rglob('*'):
 if p.is_file(): index[signature(p)].append(p.as_posix())
rows=[]; errors=[]; packs=collections.Counter()
def add(pack,archive,name,size,crc):
 t=Path(name).suffix.lower()
 kind='audio' if t in ('.wav','.ogg','.mp3','.flac') else 'image' if t in ('.png','.jpg','.gif','.webp','.jpeg') else 'other'
 tags=','.join(k for k,v in dict(items='item|weapon|loot|relic|treasur|armor|armour|potion|shield',actors='charact|npc|enem|hero|monster|boss',effects='slash|effect|spark|impact|hit',rights='licen|readme|terms|credit').items() if re.search(v,archive+' '+name,re.I))
 rows.append([pack,archive,name,size,'%08X'%crc,kind,tags,' | '.join(index.get((size,crc),[]))])
def walk(pack,path,f):
 try:
  packs[path]+=1
  if path.lower().endswith('.zip'):
   with zipfile.ZipFile(f) as z:
    for a in z.infolist():
     if a.is_dir():continue
     if a.filename.lower().endswith(('.zip','.rar','.7z')):
      with tempfile.NamedTemporaryFile(delete=False) as h:h.write(z.read(a))
      try:walk(pack,path+'!'+a.filename,h.name)
      finally:Path(h.name).unlink()
     else:add(pack,path,a.filename,a.file_size,a.CRC)
  else:
   data=subprocess.check_output(['7z','l','-slt','-ba','-sccUTF-8',str(f)]).decode('utf8')
   for x in re.split(r'\r?\n\r?\n',data):
    d=dict(l.split(' = ',1) for l in x.splitlines() if ' = ' in l)
    if d and d.get('Folder')!='+' and not d.get('Attributes','').startswith('D'):add(pack,path,d['Path'],int(d['Size']),int(d.get('CRC') or '0',16))
 except Exception as e: errors.append([path,str(e)])
for p in sorted((root/'downloads').rglob('*')):
 if not p.is_file():continue
 r=p.relative_to(root/'downloads')
 pack='/'.join(r.parts[:2])
 if p.suffix.lower() in ('.zip','.rar','.7z'):walk(pack,r.as_posix(),p)
 else:add(pack,'loose',r.as_posix(),*signature(p))
with open('Pack_inventory.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['Collection','Container','Member','Bytes','CRC32','Type','Name hints','Matching runtime file by size and CRC']);w.writerows(rows)
with open('Pack_audit.md','w',encoding='utf8') as f:
 print('# Ashen Veil asset audit\n\n',len(packs),'archives and',len(rows),'files including loose media.',len(errors),'read errors.\n\nArchive inventories use member metadata. Matches compare size and CRC against assets on disk. Crops, conversions and atlas regions require separate provenance checks. Name hints help locate sheets and do not establish usage or licensing.\n\n| Collection | Images | Audio | Other | Item hints | Matches |\n|---|---:|---:|---:|---:|---:|',file=f)
 for pack in sorted(set(a[0] for a in rows)):
  group=[a for a in rows if a[0]==pack]
  print('|',pack,'|',' | '.join(str(sum(a[5]==k for a in group)) for k in ['image','audio','other']),'|',sum('items' in a[6] for a in group),'|',sum(bool(a[7]) for a in group),'|',file=f)
 for err in errors:print(err,file=f)
print(len(packs),len(rows),len(errors),errors[:4])
