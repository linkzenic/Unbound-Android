from pathlib import Path
import json,zipfile,struct,re,collections,hashlib,ast
import argparse
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--tree',type=Path);p.add_argument('--output',type=Path);a=p.parse_args();w=a.work;root=Path(__file__).resolve().parents[2];source=(root/'tools/graphics/audit_missing_link_reloaded.py').read_text();astroot=ast.parse(source)
exec(compile(ast.Module(body=[n for n in astroot.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),'<texture helpers>','exec'))
FMT={1:(0,3),2:(0,2),3:(2,0),4:(2,1),5:(4,0),6:(4,1),7:(3,0),8:(3,1),9:(3,2)}
tree=json.loads((a.tree or w/'reloaded/remaining-source-index.json').read_text());lookup=collections.defaultdict(list)
for f in tree:
 if f['type']!='blob' or not f['path'].endswith('.png'):continue
 m=re.search(r'#([0-9A-Fa-f]{8})#(\d)#(\d)(?:#([0-9A-Fa-f]{8}|\$))?_(\w+)\.png',f['path'])
 if m:lookup[(m[1].upper(),int(m[2]),int(m[3]))].append(dict(f,palette_crc=m[4].upper() if m[4] else None))
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as z:tex={n:texture(z.read(n)) for n in z.namelist() if not n.endswith('.meta')};tex={n:t for n,t in tex.items() if t}
links=json.loads((w/'reloaded/ml-palette-links.json').read_text())['links'];scene_pals=json.loads((w/'reloaded/ml-scene-palettes.json').read_text())
for n,h in scene_pals['palette_hex'].items():b=bytes.fromhex(h);tex[n]=(2,len(b)//2,1,b)
for n,ps in scene_pals['links'].items():links[n]=sorted(set(links.get(n,[]))|set(ps))
remaining=json.loads((w/'reloaded/remaining-texture-candidates.json').read_text())['paths'];results=[]
for n in remaining:
 typ,wd,ht,b=tex[n];fmt,sz=FMT[typ];c=crc(b,wd,ht,sz);opts=lookup.get((c,fmt,sz),[]);pals=[]
 if typ in (3,4):
  mx=max(b) if typ==4 else max(max(v>>4,v&15) for v in b)
  for pn in links.get(n,[]):
   pb=tex[pn][3]
   if len(pb)>=2*(mx+1):pals.append((pn,crc(pb,mx+1,1,2)))
 good=[f for f in opts if f['palette_crc'] is None or (pals and len(pals)==len(links.get(n,[])) and all(pc==f['palette_crc'] for _,pc in pals))]
 results.append({'source':n,'original':{'type':typ,'width':wd,'height':ht,'sha256':hashlib.sha256(b).hexdigest()},'crc':c,'palette_matches':pals,'referenced_palettes':links.get(n,[]),'options':opts,'verified_options':good})
prologues=[]
for i in range(5):
 strips=[tex[f'objects/object_ml_prologue/gMlPrologue{i}Strip{j:02}Tex'][3] for j in range(24)];raw=b''.join(strips);pal=tex[f'objects/object_ml_prologue/gMlPrologue{i}TLUT'][3];pc=crc(pal,16,1,2);matched=[]
 for height in [8,16,24,32,48,64,96,192]:
  for start in range(0,192-height+1,8):
   b=raw[start*160:(start+height)*160];c=crc(b,320,height,0)
   for f in lookup.get((c,2,0),[]):matched.append({'start':start,'height':height,'texture_crc':c,'palette_crc_expected':pc,'artwork':f})
 prologues.append({'frame':i,'palette_crc':pc,'full_image_crc':crc(raw,320,192,0),'options':matched})
out={'remaining_candidates':len(results),'hash_matched':sum(bool(r['options']) for r in results),'palette_verified':sum(bool(r['verified_options']) for r in results),'records':results,'prologue_reassembled_checks':prologues,'source_pngs_indexed':sum(len(v) for v in lookup.values())};(a.output or w/'reloaded/remaining-expanded-audit.json').write_text(json.dumps(out,indent=2));print({k:v for k,v in out.items() if k not in ['records','prologue_reassembled_checks']})
