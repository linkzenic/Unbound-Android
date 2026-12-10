"""Wrap the existing verified NMQ scene overlay as an Unbound game; preserve original resources."""
import argparse,hashlib,json,zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
manifest={'name':'NewMasterQuest','version':'3.0-unbound-preview.2','author':'New Master Quest creators; native adaptation by Linkzenic','description':'New Master Quest 3.0 native full-game playtest. Uses original OoT game data. Full progression remains under player testing.','requires':['romhacks/new-master-quest/v3'],'quest':{'key':'new-master-quest','name':'New Master Quest','label':'NMQ','kind':'romhack','adopt_original_files':False,'ocarina_song_autosave_guard':False}}
assert a.source.resolve()!=a.output.resolve()
with zipfile.ZipFile(a.source) as z,zipfile.ZipFile(a.output,'w',zipfile.ZIP_DEFLATED) as target:
 assert 'romhacks/new-master-quest/v3' in z.namelist()
 for name in z.namelist():target.writestr(name,z.read(name))
 target.writestr('manifest.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(a.source) as z,zipfile.ZipFile(a.output) as wrapped:
 assert all(z.read(n)==wrapped.read(n) for n in z.namelist())
print(json.dumps({'bytes':a.output.stat().st_size,'sha256':hashlib.sha256(a.output.read_bytes()).hexdigest(),'original_resources_unchanged':True}))
