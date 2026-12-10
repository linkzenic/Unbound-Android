from pathlib import Path
import sys,struct,json,ast,hashlib,zipfile
import argparse
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);a=p.parse_args();w=a.work;pipe=w/'MissingShip/pipeline';sys.path.insert(0,str(pipe));from yaz0 import get_file
rom=(w/'missing-link-v2-US.z64').read_bytes();E=[];p=0x12f70
while True:
 e=struct.unpack_from('>IIII',rom,p);p+=16
 if e==(0,0,0,0):break
 E.append(e)
FMT={0:'rgba',1:'yuv',2:'ci',3:'ia',4:'i'};SIZ={0:4,1:8,2:16,3:32}
text=(pipe/'gen_textures.py').read_text();module=ast.parse(text);fn=next(x for x in module.body if isinstance(x,ast.FunctionDef) and x.name=='scan_room');source=ast.get_source_segment(text,fn)
source=source.replace('found[key]=(FMT.get(rfmt,\'?\')+str(SIZ.get(rsiz,0)), wdt, hgt,','found.setdefault(key,set()).add((FMT.get(rfmt,\'?\')+str(SIZ.get(rsiz,0)), wdt, hgt,').replace('(tlut & 0xFFFFFF) if (tlut and (tlut>>24)==0x02) else None)','(tlut & 0xFFFFFF) if (tlut and (tlut>>24)==0x02) else None))')
exec(source)
m=json.loads((pipe/'ml_full_map.json').read_text());links={};palettes={}
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as z:
 for sdma,info in m.items():
  scene=get_file(rom,*E[int(sdma)]);allfound={}
  for room in info['rooms']:
   found,_=scan_room(room,int(sdma))
   for off,uses in found.items():allfound.setdefault(off,set()).update(uses)
  name=info['scene'];prefix='scenes/'+('nonmq' if info['slot'] in list(range(10))+[11,13] else 'shared')+'/'+name+'/'
  for off,uses in allfound.items():
   path=prefix+name+'Tex_'+f'{off:06X}'
   if path not in z.namelist():continue
   b=z.read(path);kind,wd,ht=struct.unpack_from('<III',b,64);v=struct.unpack_from('<I',b,8)[0];pixels=b[80 if v==0 else 92:]
   if pixels!=scene[off:off+len(pixels)]:continue
   for fmt,width,height,paloff in uses:
    if not fmt.startswith('ci') or paloff is None or (width,height)!=(wd,ht):continue
    pid=f'rom-scene/{name}/{paloff:06X}'
    size=32 if fmt=='ci4' else 512;pal=scene[paloff:paloff+size]
    if len(pal)!=size:continue
    palettes[pid]=pal.hex();links.setdefault(path,set()).add(pid)
(w/'reloaded/ml-scene-palettes.json').write_text(json.dumps({'links':{n:sorted(v) for n,v in links.items()},'palette_hex':palettes},indent=2));print('scene textures verified against ROM',len(links),'palettes',len(palettes),'multiple',sum(len(v)>1 for v in links.values()))
