from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
import json,zipfile,struct
import argparse
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();w=a.work;out=a.output_dir
d=json.loads((out/'missing-link-reloaded-mapping-review.json').read_text());records=[r for r in d['review'] if r['status']=='mapped'];palhex=json.loads((w/'reloaded/ml-scene-palettes.json').read_text())['palette_hex']
# A representative environment texture from each area, plus distinctive characters/items/boss artwork.
requests=['Cluck Cluck Ranch','Deep Woods','Deku Grove','Deku Road','Kokiri Forest','Lost Woods','Monktown Valley','Hollow Root Keep','Hollow Root Keep/Boss','NPC/Ghost Saria','NPC/Malon','Objects/Birth Certificate']
selected=[]
for name in requests:
 rs=[r for r in records if r['artwork_path'].split('/The Missing Link/')[1].startswith(name+'/')]
 if name=='Hollow Root Keep':rs=[r for r in rs if '/Boss/' not in r['artwork_path']]
 if rs:selected.append(min(rs,key=lambda r:(r['original']['width']!=r['original']['height'],abs(r['original']['width']-32),r['source'])))
def expand5(v):return (v<<3)|(v>>2)
def rgba16(b):
 return [(expand5(x>>11),expand5((x>>6)&31),expand5((x>>1)&31),255*(x&1)) for (x,) in struct.iter_unpack('>H',b)]
def original(z,r):
 b=z.read(r['source']);ver=struct.unpack_from('<I',b,8)[0];pixels=b[80 if ver==0 else 92:];t=r['original']['type'];wd,ht=r['original']['width'],r['original']['height']
 if t in (3,4):
  pn=r['palette_references'][0]
  if pn in palhex:pal=bytes.fromhex(palhex[pn])
  else:
   pb=z.read(pn);pal=pb[80 if struct.unpack_from('<I',pb,8)[0]==0 else 92:]
  colours=rgba16(pal);idx=list(pixels) if t==4 else [v for x in pixels for v in [x>>4,x&15]];values=[colours[x] for x in idx]
 elif t==2:values=rgba16(pixels)
 elif t==1:values=list(struct.iter_unpack('4B',pixels))
 elif t in (5,7):
  ns=[v for x in pixels for v in [x>>4,x&15]]
  values=[(v*17,)*4 for v in ns] if t==5 else [(((v>>1)*255//7),)*3+(255*(v&1),) for v in ns]
 elif t==6:values=[(v,)*4 for v in pixels]
 elif t==8:values=[((v>>4)*17,)*3+((v&15)*17,) for v in pixels]
 elif t==9:values=[(v,)*3+(alpha,) for v,alpha in struct.iter_unpack('2B',pixels)]
 im=Image.new('RGBA',(wd,ht));im.putdata(values);return im
canvas=Image.new('RGB',(1000, len(selected)//3*230),(24,26,31));draw=ImageDraw.Draw(canvas)
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as z,zipfile.ZipFile(out/'MissingLink-Reloaded-HD.o2r') as hd:
 for i,r in enumerate(selected):
  x,y=(i%3)*333,(i//3)*230;name=r['artwork_path'].split('/The Missing Link/')[1].rsplit('/',1)[0];draw.text((x+8,y+6),name,fill='white')
  before=original(z,r);raw=hd.read('alt/'+r['target']);meta=r['target_metadata'];after=Image.frombytes('RGBA',(meta['width'],meta['height']),raw[92:])
  for j,(im,mode) in enumerate([(before,Image.Resampling.NEAREST),(after,Image.Resampling.LANCZOS)]):
   im=ImageOps.contain(im,(150,166),method=mode);back=Image.new('RGBA',(150,166),(75,77,83,255));back.alpha_composite(im,((150-im.width)//2,(166-im.height)//2));canvas.paste(back.convert('RGB'),(x+8+j*158,y+26));draw.text((x+8+j*158,y+198),('Original' if j==0 else 'Reloaded HD')+f' {before.width if j==0 else after.width}x{before.height if j==0 else after.height}',fill='white')
canvas.save(out/'missing-link-reloaded-texture-preview.jpg',quality=91);print('preview pairs',len(selected))
