"""Package existing HD artwork for ML's original 160x160 logo draw contract.

No ROMs, fonts, or source graphics are bundled with this script. The font bridge
reads the user's installed HD pack at runtime. Input artwork remains untouched.
Requires macOS Swift/CoreGraphics to decode an existing PNG without resampling.
"""
from pathlib import Path
import argparse, hashlib, json, struct, subprocess, tempfile, zipfile
p=argparse.ArgumentParser();p.add_argument('--artwork',type=Path,required=True);p.add_argument('--world',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);a=p.parse_args()
source=a.artwork.read_bytes();assert source[:8]==b'\x89PNG\r\n\x1a\n'
w,h=struct.unpack('>II',source[16:24]);assert w>=640 and w>=h and w<=4096
with zipfile.ZipFile(a.world) as z:
 original=z.read('objects/object_ml_mag/gMlTitleLogoTex')
assert struct.unpack('<4I',original[64:80])==(1,160,160,160*160*4)
a.scratch.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='hd-logo-',dir=a.scratch) as temp:
 raw=Path(temp)/'logo.rgba';subprocess.run(['swift',str(Path(__file__).with_name('decode_ui_logo.swift')),str(a.artwork),str(raw)],check=True)
 rgba=raw.read_bytes();assert len(rgba)==w*h*4
 # Match the original artwork's vertical centre (alpha rows 52..129 of 160).
 top=round(w*(52+129+1)/2/160-h/2);assert 0<=top<=w-h
 canvas=bytes(top*w*4)+rgba+bytes((w-top-h)*w*4)
 header=bytearray(original[:64]);struct.pack_into('<I',header,8,1)
 texture=bytes(header)+struct.pack('<IIIIffI',1,w,w,1,w/160,w/160,len(canvas))+canvas
 a.output.parent.mkdir(parents=True,exist_ok=True)
 metadata={'name':'Unbound HD UI','description':'HD Missing Link logo. Latin NTSC fonts reuse installed HD glyphs through the engine bridge.','artwork_sha256':hashlib.sha256(source).hexdigest(),'source_dimensions':[w,h],'texture_dimensions':[w,w],'logical_dimensions':[160,160],'artwork_top':top,'title_text':'PRESS START uses the OoT glyph renderer and installed font assets. Approved credit textures retain their typeface and are drawn at 80 percent.','revision':4}
 with zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('alt/objects/object_ml_mag/gMlTitleLogoTex',texture)
  with zipfile.ZipFile(Path(__file__).with_name('accepted_title_credits.o2r')) as credits:
   for key in credits.namelist():
    assert key in {'alt/objects/object_ml_mag/gMlTitleText1Tex','alt/objects/object_ml_mag/gMlTitleText2Tex'}
    z.writestr(key,credits.read(key))
  z.writestr('hd-ui-source.json'  ,json.dumps(metadata,indent=2)+'\n')
print(json.dumps({'output':str(a.output),'texture':[w,w],'source_untouched':True}))
