"""Build resource-only aliases against verified existing graphics; never embed source pixels.

Audit mode intentionally holds back divergent HD artwork and palette-dependent
matches. Exact original pixels alone do not justify borrowing a coloured CI texture.
"""
from pathlib import Path
import argparse,collections,hashlib,json,struct,zipfile
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args();w=a.work
candidates=json.loads((w/'texture-coverage-audit.json').read_text())['possible_hd_aliases_by_exact_original_pixels']
fp={}
for line in (w/'hd-compat/hd-sha256-fingerprints.tsv').read_text().splitlines():
 pack,path,version,kind,width,height,flags,digest,size,hscale,vscale=line.split('\t')
 assert len(digest)==64
 fp[path[4:]]={'pack':pack,'version':int(version),'type':int(kind),'width':int(width),'height':int(height),'flags':int(flags),'sha256':digest,'bytes':int(size),'hscale_bits':int(hscale),'vscale_bits':int(vscale)}
def signature(b):
 assert b[4:8]==b'XETO'
 version=struct.unpack_from('<I',b,8)[0];kind,width,height=struct.unpack_from('<III',b,64)
 offset=80 if version==0 else 92
 if version:assert struct.unpack_from('<I',b,76)[0]==0,'Base comparison expects original pixels'
 return kind,width,height,hashlib.sha256(b[offset:]).hexdigest()
base={}
for filename in ['oot.o2r','oot-unbound.o2r']:
 with zipfile.ZipFile(w/'base'/filename) as z:
  for targets in candidates.values():
   for target in targets:
    if target in z.namelist() and target not in base:base[target]=z.read(target)
base_names=set()
for filename in ['oot.o2r','oot-unbound.o2r']:
 with zipfile.ZipFile(w/'base'/filename) as z:base_names.update(z.namelist())
records=[]
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as world:
 for source,targets in sorted(candidates.items()):
  assert source not in base_names,'Never override a shared base-game path'
  assert not source.startswith('/') and '..' not in source.split('/')
  original=world.read(source);sig=signature(original)
  for target in targets:assert sig==signature(base[target]),'Audit candidate no longer matches original texture pixels'
  groups={tuple(sorted((k,v) for k,v in fp[target].items() if k!='pack')) for target in targets}
  record={'source':source,'original':{'type':sig[0],'width':sig[1],'height':sig[2],'pixel_sha256':sig[3]},'candidate_targets':targets}
  if sig[0] in (3,4):
   record.update(status='deferred_palette',reason='Matching index pixels use a different colour palette: ML thief eyes versus OoT Gerudo red eyes.')
  elif len(groups)!=1:
   record.update(status='deferred_artwork_choice',reason='Identical original pixels have different HD replacements; choose by visual scene context.')
  else:
   # Prefer the same scene family when identical HD copies exist at several paths.
   prefix='/'.join(source.split('/')[:2])+'/'
   target=min(targets,key=lambda t:(not t.startswith(prefix),not t.startswith(source.split('/')[0]+'/'),t))
   hd=fp[target];assert hd['version'] in (0,1)
   if hd['width']<=sig[1] and hd['height']<=sig[2]:
    record.update(status='skipped_no_resolution_gain',reason='Existing winner remains original resolution; its legacy resource version also differs from the Reloaded fallback.',target=target,target_metadata=hd,scale=[hd['width']/sig[1],hd['height']/sig[2]])
   else:
    record.update(status='mapped',target=target,target_metadata=hd,scale=[hd['width']/sig[1],hd['height']/sig[2]])
  records.append(record)
counts=dict(collections.Counter(r['status'] for r in records));assert len(records)==101 and counts=={'mapped':66,'skipped_no_resolution_gain':12,'deferred_palette':3,'deferred_artwork_choice':20}
report={'schema_version':1,'name':'Missing Link HD Compatibility','version':'0.1.0','reviewed_candidates':len(records),'counts':counts,'mapping_strategy':'alt-only .meta aliases to existing resources; source paths unique to ML; user graphics order remains authoritative','no_embedded_texture_pixels':True,'hd_fingerprint':'SHA-256 of full replacement pixel payload plus complete texture sampling metadata','original_match':'Same original format, dimensions and SHA-256 pixel payload','palette_check':'Thief-eye CI8 indices match Gerudo red eyes, but TLUT contents differ; all three excluded','runtime_validation':'pending native loader verification','review':records}
a.output.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as z:
 z.writestr('manifest.json',json.dumps({'name':'missinglink-hd-compatibility','author':'Linkzenic','version':'0.1.0','description':'Checked texture path aliases for Missing Link. Reads installed HD graphics without copying them; ambiguous artwork and palette mismatches excluded.'},indent=2)+'\n')
 for r in records:
  if r['status']!='mapped':continue
  meta={'path':'alt/'+r['target'],'format':'Binary','type':'Texture','version':r['target_metadata']['version'],'isCustom':True}
  z.writestr('alt/'+r['source']+'.meta',json.dumps(meta,separators=(',',':'))+'\0')
 z.writestr('compatibility-map.json',json.dumps(report,indent=2)+'\n')
a.report.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'output':str(a.output),'bytes':a.output.stat().st_size,'counts':counts,'higher_resolution_mappings':sum(r['status']=='mapped' and max(r['scale'])>1 for r in records)}))
