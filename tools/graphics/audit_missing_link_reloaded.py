from pathlib import Path
import json,zipfile,struct,re,collections,hashlib,xml.etree.ElementTree as ET
import argparse
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);a=p.parse_args();w=a.work
FMT={1:(0,3),2:(0,2),3:(2,0),4:(2,1),5:(4,0),6:(4,1),7:(3,0),8:(3,1),9:(3,2)}
def crc(b,width,height,size):
 row=width*(1<<size)//2
 if row<4 or len(b)<row*height:return None
 b=b''.join(b[i:i+4][::-1] for i in range(0,len(b),4))
 c=0
 for i,y in enumerate(range(height-1,-1,-1)):
  for x in range(row-4,-1,-4):
   v=int.from_bytes(b[i*row+x:i*row+x+4],'little')^x
   c=(((c<<4)|(c>>28))+v)&0xffffffff
  c=(c+(v^y))&0xffffffff
 return f'{c:08X}'
def texture(b):
 if b[4:8]!=b'XETO':return None
 ver=struct.unpack_from('<I',b,8)[0];typ,wd,ht=struct.unpack_from('<III',b,64);off=80 if ver==0 else 92
 return typ,wd,ht,b[off:]
pairs=re.findall(r'cp "_temp/THE LEGEND OF ZELDA#([^"$]+)\$EXT" "\$PORT/([^"$]+)\$EXT"',(w/'reloaded/ship.sh').read_text())
canonical=collections.defaultdict(list)
for k,n in pairs:canonical[k+'.png'].append(n)
lookup=collections.defaultdict(list)
for f in json.loads((w/'reloaded/ml-source-tree.json').read_text()):
 if f['type']!='blob' or not f['path'].endswith('.png'):continue
 m=re.search(r'#([0-9A-F]{8})#(\d)#(\d)(?:#([0-9A-F]{8}))?_(\w+)\.png',f['path'])
 if m:lookup[m.group(1,2,3)].append(dict(f,texture_crc=m[1],fmt=int(m[2]),format_size=int(m[3]),palette_crc=m[4],canonical_targets=canonical.get(Path(f['path']).name.removeprefix('THE LEGEND OF ZELDA#'),[])))
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as z:tex={n:texture(z.read(n)) for n in z.namelist() if not n.endswith('.meta')};tex={n:t for n,t in tex.items() if t}
# Palette candidates must exist in the same object/scene group; explicit XML links are added below.
pals=collections.defaultdict(list)
for n,t in tex.items():
 if any(s in n.lower() for s in ['tlut','palette']):pals[n.rsplit('/',1)[0]].append((n,t))
links=json.loads((w/'reloaded/ml-palette-links.json').read_text())['links']
scene_pals=json.loads((w/'reloaded/ml-scene-palettes.json').read_text())
for n,hexdata in scene_pals['palette_hex'].items():
 b=bytes.fromhex(hexdata);tex[n]=(2,len(b)//2,1,b)
for n,ps in scene_pals['links'].items():links[n]=sorted(set(links.get(n,[]))|set(ps))
records=[];counts=collections.Counter()
for n,(typ,wd,ht,b) in tex.items():
 if typ not in FMT or any(s in n.lower() for s in ['tlut','palette']):continue
 fmt,sz=FMT[typ];c=crc(b,wd,ht,sz)
 opts=lookup.get((c,str(fmt),str(sz)),[])
 if not opts:continue
 pal_matches=[];mx=None
 if typ in (3,4):
  mx=max(b) if typ==4 else max(max(v>>4,v&15) for v in b)
  for pn in links.get(n,[]):
   pt=tex[pn]
   if len(pt[3])>=2*(mx+1):
    pc=crc(pt[3],mx+1,1,2)
    if pc:pal_matches.append((pn,pc))
 verified=[f for f in opts if f['palette_crc'] is None or (pal_matches and len(pal_matches)==len(links.get(n,[])) and all(pc==f['palette_crc'] for _,pc in pal_matches))]
 rec={'source':n,'original':{'type':typ,'width':wd,'height':ht,'sha256':hashlib.sha256(b).hexdigest()},'crc':c,'options':opts,'palette_matches':pal_matches,'referenced_palettes':links.get(n,[]),'max_palette_index':mx,'verified_options':verified}
 counts['matched_texture_hash']+=1;counts['palette_verified' if verified else 'palette_unresolved']+=1;records.append(rec)
out={'counts':dict(counts),'records':records};(w/'reloaded/ml-hash-probe.json').write_text(json.dumps(out,indent=2));print(counts);
# Independent stock validation: same Rice CRC algorithm must reproduce author's OoT mapping.
valid=total=0
with zipfile.ZipFile(w/'base/oot.o2r') as z:
 for k,n in pairs:
  if n not in z.namelist():continue
  t=texture(z.read(n))
  if not t or t[0] not in FMT:continue
  typ,wd,ht,b=t;fmt,sz=FMT[typ];m=re.match(r'([A-F0-9]+)#(\d)#(\d)',k)
  total+=1
  if m and (m[1],int(m[2]),int(m[3]))==(crc(b,wd,ht,sz),fmt,sz):valid+=1
print('stock Rice validation',valid,total)
