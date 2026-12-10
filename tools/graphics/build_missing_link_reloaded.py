"""Package hash/palette-checked Reloaded artwork under ML-only alternate paths.

Inputs are local audit results and pinned, Git-blob-verified upstream PNGs. No ROM
or original game pixels are written to the output. Existing graphics stay intact.
Requires Pillow. Matching scripts record how palette references were established.
"""
from pathlib import Path
import argparse,collections,hashlib,json,struct,zipfile
from PIL import Image

p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--prior-report',type=Path,required=True);p.add_argument('--audit',type=Path);p.add_argument('--art-folder',type=Path);p.add_argument('--display-name',default='Missing Link Reloaded HD');p.add_argument('--resource-prefix',default='missinglink-reloaded');p.add_argument('--scoped-icon-audit',type=Path);a=p.parse_args();w=a.work
assert a.resource_prefix and all(c.isalnum() or c=='-' for c in a.resource_prefix)
commit='2340c033932f5ea0a9e62ce0eb2edb7baf680fc4'
probe=json.loads((a.audit or w/'reloaded/ml-hash-probe.json').read_text())
previous=json.loads(a.prior_report.read_text());prior={r['source'] for r in previous['review'] if r['status']=='mapped'}
base=set()
for name in ['oot.o2r','oot-unbound.o2r']:
 with zipfile.ZipFile(w/'base'/name) as z:base.update(z.namelist())
# Preserve the player's approved title logo/lettering and any existing direct replacements.
existing=set(json.loads((w/'texture-coverage-audit.json').read_text())['matched'])
bpp={1:4,2:2,3:.5,4:1,5:.5,6:1,7:.5,8:1,9:2}
records=[];payloads={};artwork={};counts=collections.Counter()
with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as world:
 for r in probe['records']:
  source=r['source'];record={'source':source,'original':r['original'],'texture_crc':r['crc']}
  reason=None
  if source in base:reason='shared_base_path'
  elif source in prior:reason='existing_compatibility_mapping'
  elif source.startswith('objects/object_ml_mag/'):reason='preserve_approved_title_ui'
  elif source in existing:reason='existing_direct_replacement'
  elif not r['verified_options']:reason='palette_not_verified'
  elif len({o['sha'] for o in r['verified_options']})!=1:reason='ambiguous_artwork'
  if reason:
   counts[reason]+=1;record['status']=reason;records.append(record);continue
  art=r['verified_options'][0];sha=art['sha'];png=(a.art_folder or w/'reloaded/ml-art')/(sha+'.png');blob=png.read_bytes()
  assert hashlib.sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest()==sha
  assert source not in base and not source.startswith('/') and '..' not in source.split('/')
  with Image.open(png) as im:
   ow,oh=r['original']['width'],r['original']['height'];iw,ih=im.size
   if iw*oh!=ih*ow or iw%ow or ih%oh:
    record.update(status='dimension_mismatch',artwork=art['path'],artwork_dimensions=[iw,ih]);records.append(record);counts[record['status']]+=1;continue
   scale=min(iw//ow,8,1024//max(ow,oh))
   if scale<=1:
    record['status']='no_resolution_gain';records.append(record);counts[record['status']]+=1;continue
   width,height=ow*scale,oh*scale;image=im.convert('RGBA')
   if image.size!=(width,height):image=image.resize((width,height),Image.Resampling.LANCZOS)
   pixels=image.tobytes()
  # Raw RGBA replacements for CI textures must bypass the renderer's TLUT import path.
  original=world.read(source);original_version=struct.unpack_from('<I',original,8)[0]
  assert struct.unpack_from('<III',original,64)==(r['original']['type'],ow,oh)
  assert hashlib.sha256(original[80 if original_version==0 else 92:]).hexdigest()==r['original']['sha256']
  kind=r['original']['type'];replacement_kind=1 if kind in (3,4) else kind
  horizontal=scale*4/bpp[kind];vertical=float(scale)
  key=f'{a.resource_prefix}/textures/{sha}-{kind}-{width}x{height}'
  header=bytearray(world.read(source)[:64]);struct.pack_into('<I',header,8,1)
  resource=bytes(header)+struct.pack('<IIIIffI',replacement_kind,width,height,1,horizontal,vertical,len(pixels))+pixels
  if key in payloads:assert payloads[key]==resource
  payloads[key]=resource
  artwork[sha]={'source_path':art['path'],'git_blob_sha1':sha,'source_png_sha256':hashlib.sha256(blob).hexdigest(),'source_dimensions':[iw,ih]}
  record.update(status='mapped',target=key,original={**r['original'],'pixel_sha256':r['original']['sha256']},scale=[scale,scale],target_metadata={'pack':a.output.name,'version':1,'type':replacement_kind,'width':width,'height':height,'flags':1,'h_byte_scale':horizontal,'v_pixel_scale':vertical,'pixel_sha256':hashlib.sha256(pixels).hexdigest(),'bytes':len(pixels)},artwork_blob=sha,artwork_path=art['path'],palette_crc=art['palette_crc'],palette_references=r['referenced_palettes'],palette_hashes=r['palette_matches'])
  records.append(record);counts['mapped']+=1
# Shared item IDs require ML-only code hooks: never create alt/<vanilla item path>.
if a.scoped_icon_audit:
 icon_keys={'textures/icon_item_static/gItemIconBoomerangTex':'hourglass','textures/icon_item_static/gItemIconBulletBag40Tex':'soul-charged-sword'}
 with zipfile.ZipFile(w/'base/MissingLink_Unbound.o2r') as world:
  for r in json.loads(a.scoped_icon_audit.read_text())['records']:
   source=r['source'];assert source in icon_keys
   original=world.read(source);ver=struct.unpack_from('<I',original,8)[0]
   assert struct.unpack_from('<III',original,64)==(1,32,32)
   assert hashlib.sha256(original[80 if ver==0 else 92:]).hexdigest()==r['original']['sha256']
   assert len({o['sha'] for o in r['verified_options']})==1
   art=r['verified_options'][0];sha=art['sha'];blob=((a.art_folder or w/'reloaded/ml-art')/(sha+'.png')).read_bytes()
   assert hashlib.sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest()==sha
   import io
   with Image.open(io.BytesIO(blob)) as im:
    iw,ih=im.size;assert iw==ih and iw%32==0
    scale=min(iw//32,8);assert scale>1
    width=height=32*scale;image=im.convert('RGBA')
    if image.size!=(width,height):image=image.resize((width,height),Image.Resampling.LANCZOS)
    pixels=image.tobytes()
   key='missinglink/graphics/icons/'+icon_keys[source]
   header=bytearray(original[:64]);struct.pack_into('<I',header,8,1)
   payloads[key]=bytes(header)+struct.pack('<IIIIffI',1,width,height,1,float(scale),float(scale),len(pixels))+pixels
   artwork[sha]={'source_path':art['path'],'git_blob_sha1':sha,'source_png_sha256':hashlib.sha256(blob).hexdigest(),'source_dimensions':[iw,ih]}
   records.append({'source':source,'original':r['original'],'status':'mapped','mapping_kind':'scoped_icon','alternate_load_path':'alt/'+key,'target':key,'scale':[scale,scale],'target_metadata':{'pack':a.output.name,'version':1,'type':1,'width':width,'height':height,'flags':1,'h_byte_scale':scale,'v_pixel_scale':scale,'pixel_sha256':hashlib.sha256(pixels).hexdigest(),'bytes':len(pixels)},'artwork_blob':sha,'artwork_path':art['path'],'texture_crc':r['crc'],'runtime_requirement':'ML code-mod icon hooks; active missinglink quest, alternate assets enabled, and private resource present. Generic OoT item paths remain untouched.'})
   counts['scoped_icons']+=1
report={'schema_version':1,'name':a.display_name,'version':'0.1.0','upstream':{'author':'GhostlyDark and OoT Reloaded contributors','repository':'https://github.com/GhostlyDark/OoT-Reloaded','commit':commit,'directory':'THE LEGEND OF ZELDA/Hacks/The Missing Link'},'counts':dict(counts),'unique_artwork_images':len(artwork),'unique_texture_resources':len(payloads),'resolution_policy':'Use source artwork at up to 8x original dimensions, capped at 1024 pixels per edge. Never upscale beyond source. Matches the installed HD pack 8x scale for ordinary textures.','priority':'Below existing user graphics and the previous 66-mapping compatibility pack. ML-only paths exclude shared vanilla resource names.','matching':'Rice texture checksum, N64 format/size, source aspect ratio/integer scale; CI textures additionally require every traced palette to match the author palette checksum. Palette references come from archived display lists, explicit extraction XML and ROM scene display-list scans.','limits':['Resource paths are not unique visible assets; many share one artwork image.','Not a whole-game coverage percentage. Shared base paths and existing replacements are intentionally excluded.','Unverified palette/artwork candidates are deferred. Runtime loader and visual validation are reported separately.'],'runtime_validation':'pending','review':records,'artwork':artwork}
a.output.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for key,resource in sorted(payloads.items()):z.writestr('alt/'+key,resource)
 for r in records:
  if r['status']!='mapped' or r.get('mapping_kind')=='scoped_icon':continue
  meta={'path':'alt/'+r['target'],'format':'Binary','type':'Texture','version':1,'isCustom':True}
  z.writestr('alt/'+r['source']+'.meta',json.dumps(meta,separators=(',',':'))+'\0')
 z.writestr('manifest.json',json.dumps({'name':a.output.stem.lower(),'author':'Linkzenic; artwork by GhostlyDark and OoT Reloaded contributors','version':'0.1.0','description':'HD Missing Link artwork mapped to Unbound resources. Load below existing graphics packs.'},indent=2)+'\n')
 z.writestr('reloaded-source-map.json',json.dumps(report,indent=2)+'\n')
 z.writestr('CREDITS.txt','Artwork: GhostlyDark and the OoT Reloaded contributors.\nSource: https://github.com/GhostlyDark/OoT-Reloaded\nPinned revision: '+commit+'\nMapping and packaging: Linkzenic.\n')
a.report.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'output':str(a.output),'bytes':a.output.stat().st_size,'counts':dict(counts),'unique_artwork':len(artwork),'unique_texture_resources':len(payloads)}))
