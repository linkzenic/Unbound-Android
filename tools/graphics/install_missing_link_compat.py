"""Enable already-staged graphics on the explicitly selected Odin after restart approval.

Uses a single shared Reloaded archive. Backs up fresh configurations and saves,
changes only mod order, then checks that existing mod order/save bytes survived.
"""
from pathlib import Path,PurePosixPath
import argparse,subprocess,json,hashlib,shlex
p=argparse.ArgumentParser();p.add_argument('--adb',required=True);p.add_argument('--serial',required=True);p.add_argument('--compat',type=Path,required=True);p.add_argument('--backup',type=Path,required=True);p.add_argument('--restart-approved',action='store_true',required=True);a=p.parse_args();a.backup.mkdir(parents=True,exist_ok=True);adb=[a.adb,'-s',a.serial]
def run(*x):return subprocess.check_output(adb+list(map(str,x)),stderr=subprocess.STDOUT)
assert 'Odin3' in run('shell','getprop','ro.product.model').decode()
package='com.linkzenic.unbound.localtest';fallback='OoT_Reloaded_v11.0.0_HD';compat='MissingLink-HD-Compatibility';unbound='/sdcard/Unbound-Preview/shipofharkinian.json';soh='/sdcard/SOH/shipofharkinian.json';stage='/sdcard/SOH/.graphics-staging/'+fallback+'.o2r';destination='/sdcard/SOH/mods/'+fallback+'.o2r'
# Do not disturb a different SoH session or let it overwrite its in-memory mod list.
processes=run('shell','ps','-A','-o','NAME').decode().splitlines()
assert not any(x.strip() in {'com.linkzenic.soh','com.linkzenic.soh.localtest'} for x in processes),'Another SoH app is running; leave it intact'
run('shell','am','force-stop',package)
configs={path:run('shell','cat',path) for path in [unbound,soh]};saves={}
for name in run('shell','ls','/sdcard/Unbound-Preview/Save').decode().splitlines():
 if name.endswith('.sav'):
  data=run('shell','cat','/sdcard/Unbound-Preview/Save/'+name);saves[name]=data;(a.backup/name).write_bytes(data)
orders={};updates={}
for path,raw in configs.items():
 label='unbound' if path==unbound else 'soh';(a.backup/(label+'-before.json')).write_bytes(raw);v=json.loads(raw);g=v['CVars']['gSettings'];old=g.get('EnabledMods','').split('|');old=[n for n in old if n and n not in [fallback,compat]];new=[fallback]+old+([compat] if path==unbound else []);g['EnabledMods']='|'.join(new);orders[path]=(old,new);updates[path]=json.dumps(v,indent=2)+'\n'
run('push',a.compat,'/sdcard/Unbound-Preview/mods/'+compat+'.o2r')
# Same-filesystem rename activates the staged 3.78 GiB archive without copying it again.
run('shell','mv',stage,destination)
for path,text in updates.items():
 local=a.backup/('unbound-after.json' if path==unbound else 'soh-after.json');local.write_text(text);run('push',local,path)
for path,(old,new) in orders.items():
 actual=json.loads(run('shell','cat',path));before=json.loads(configs[path]);assert actual['CVars']['gSettings']['EnabledMods'].split('|')==new
 actual['CVars']['gSettings']['EnabledMods']=before['CVars']['gSettings']['EnabledMods'];assert actual==before,'Only mod order may change'
for name,data in saves.items():assert run('shell','cat','/sdcard/Unbound-Preview/Save/'+name)==data,'Save changed during installation'
report={'serial':a.serial,'shared_fallback':destination,'fallback_priority':'lowest in both SoH and Unbound','existing_relative_order_preserved':True,'compatibility_pack':'/sdcard/Unbound-Preview/mods/'+compat+'.o2r','save_sha256':{n:hashlib.sha256(b).hexdigest() for n,b in saves.items()},'only_configuration_change':'CVars.gSettings.EnabledMods','restart':True}
(a.backup/'installation.json').write_text(json.dumps(report,indent=2)+'\n')
run('shell','am','start','-n',package+'/com.dishii.soh.MainActivity');print(json.dumps(report))
