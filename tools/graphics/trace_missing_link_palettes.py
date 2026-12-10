from pathlib import Path
import struct,json,zipfile,collections,xml.etree.ElementTree as ET
import argparse
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);a=p.parse_args();w=a.work
def crc64(s):
 c=0xffffffffffffffff
 for b in s.encode():
  c^=b<<56
  for _ in range(8):c=(((c<<1)^0x42F0E1EBA9EA3693) if c>>63 else c<<1)&0xffffffffffffffff
 return c
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as z:files={n:z.read(n) for n in z.namelist()}
byhash={crc64(n):n for n in files};dls={}
for n,b in files.items():
 if b[4:8]!=b'TLDO':continue
 o=72;cmds=[]
 while o+8<=len(b):
  a,v=struct.unpack_from('<II',b,o);op=a>>24;o+=8;ptr=None
  if op in (0x20,0x31,0x32,0x33,0x35,0x36,0x42):
   hi,lo=struct.unpack_from('<II',b,o);o+=8;ptr=byhash.get((hi<<32)|lo)
  cmds.append((op,a,v,ptr))
  if op==0xdf:break
 dls[n]=cmds
links=collections.defaultdict(set);evidence=collections.defaultdict(list)
def walk(n,state,seen):
 if n in seen or len(seen)>20:return
 for op,a,v,ptr in dls.get(n,[]):
  if op==0x20:
   state['image']=ptr;state['format']=(a>>21)&7
  elif op==0xf0:state['palette']=state.get('image')
  elif op in (0xf3,0xf4):
   state['texture']=state.get('image') if state.get('format')==2 else None
  elif op in (0x05,0x06,0x07,0xe4,0xe5):
   texture=state.get('texture');palette=state.get('palette')
   if texture and palette:links[texture].add(palette);evidence[texture].append(n)
  elif op==0x31 and ptr:
   walk(ptr,state,seen|{n})
   if (a>>16)&255:break
for n in dls:walk(n,{},set())
# Explicit declarations are useful for resources referenced from native actor code.
for p in (w/'MissingShip/pipeline/xml').rglob('*.xml'):
 try:root=ET.parse(p).getroot()
 except ET.ParseError:continue
 for f in root.findall('File'):
  ts=f.findall('Texture');byoff={int(t.get('Offset','0'),0):t.get('Name') for t in ts}
  for t in ts:
   if not t.get('TlutOffset'):continue
   pal=byoff.get(int(t.get('TlutOffset'),0))
   if not pal:continue
   sources=[n for n in files if n.rsplit('/',1)[-1]==t.get('Name')]
   for src in sources:
    pn=src.rsplit('/',1)[0]+'/'+pal
    if pn in files:links[src].add(pn);evidence[src].append(str(p.relative_to(w/'MissingShip')))
# Scene-segment textures are declared by the pipeline's direct N64 display-list scan.
for scene,entries in json.loads((w/'MissingShip/pipeline/scene_textures.json').read_text()).items():
 for off,(fmt,wd,ht,paloff) in entries.items():
  if paloff is None:continue
  sources=[n for n in files if n.endswith(f'/{scene}_sceneTex_{int(off,0):06X}')]
  for src in sources:
   prefix=src.rsplit('/',1)[0]+'/'
   ps=[n for n in files if n.startswith(prefix) and n.lower().endswith(f'_{paloff:06x}') and ('tlut' in n.lower())]
   for pn in ps:links[src].add(pn);evidence[src].append('pipeline/scene_textures.json')
out={'links':{n:sorted(v) for n,v in links.items()},'evidence':{n:sorted(set(v)) for n,v in evidence.items()}};(w/'reloaded/ml-palette-links.json').write_text(json.dumps(out,indent=2));print('dls',len(dls),'textures with palettes',len(links),'multi palette',sum(len(v)>1 for v in links.values()))
