"""Verify all data aliases with the installed APK's real resource loader in a separate process.

No app restart, attach, gameplay commands or original-asset writes. Test configuration
and the copied metadata pack live under /data/local/tmp/unbound-compat-check.
"""
from pathlib import Path
import argparse,json,shlex,subprocess,zipfile
p=argparse.ArgumentParser();p.add_argument('--adb',required=True);p.add_argument('--serial',required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--pack',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--fallback');p.add_argument('--code-mod',type=Path,help='Check a new Android code mod links to the installed engine without calling ModInit');p.add_argument('--self-contained',action='store_true',help='Test embedded HD resources below the complete existing graphics stack');a=p.parse_args()
r=Path(__file__).resolve().parents[2];w=a.scratch;w.mkdir(parents=True,exist_ok=True);android=r/'Android/app';cache=android/'.cxx/Debug/4673381m/arm64-v8a'
commands=json.loads((cache/'compile_commands.json').read_text());args=shlex.split(next(x for x in commands if x['file'].endswith('/mod_menu.cpp'))['command']);keep=[args[0]]
for i,x in enumerate(args[1:],1):
 if x.startswith(('-D','-I','--target=','--sysroot=')):keep.append(x)
 if x=='-isystem':keep.extend([x,args[i+1]])
libs=android/'build/intermediates/stripped_native_libs/debug/stripDebugDebugSymbols/out/lib/arm64-v8a'
with (w/'native-loader-build.log').open('w') as log:
 subprocess.run(keep+['-std=c++20','-shared','-fPIC',str(Path(__file__).with_name('native_loader_check.cpp')),'-L'+str(libs),'-lsoh','-Wl,--allow-shlib-undefined','-o',str(w/'native-loader-check.so')],check=True,stdout=log,stderr=log)
compiler=Path(args[0]).with_name('aarch64-linux-android24-clang');subprocess.run([str(compiler),str(Path(__file__).with_name('loader_bootstrap.c')),'-ldl','-o',str(w/'loader-bootstrap')],check=True)
adb=[a.adb,'-s',a.serial]
def run(*x):return subprocess.check_output(adb+list(map(str,x)),stderr=subprocess.STDOUT)
package='com.linkzenic.unbound.localtest';apk=run('shell','pm','path',package).decode().strip().removeprefix('package:');assert apk.endswith('/base.apk')
remote='/data/local/tmp/unbound-compat-check';run('shell','mkdir','-p',remote);run('shell','chmod','777',remote)
review=json.loads(a.report.read_text());entries=[x for x in review['review'] if x['status']=='mapped']
# Mount every enabled shared graphics pack, in the app's actual order, including model/texture overrides.
current=json.loads(run('shell','cat','/sdcard/Unbound-Preview/shipofharkinian.json'));settings=current['CVars']['gSettings'];folder=settings['SharedGraphicsFolder']
files=run('shell','ls '+shlex.quote(folder)).decode().splitlines();by_name={Path(n).stem:folder+'/'+n for n in files if Path(n).suffix.lower() in {'.o2r','.otr'}}
packs=[by_name[n] for n in settings['EnabledMods'].split('|') if n in by_name]

if a.self_contained:
 assert not a.fallback,'Self-contained artwork has no external fallback dependency'
 own='/sdcard/Unbound-Preview/mods';ownfiles=run('shell','ls '+shlex.quote(own)).decode().splitlines()
 own_by_name={Path(n).stem:own+'/'+n for n in ownfiles if Path(n).suffix.lower() in {'.o2r','.otr'} and n not in {'missinglink.o2r','MissingLink_Unbound.o2r'}}
 merged={**by_name,**own_by_name}
 packs=[merged[n] for n in settings['EnabledMods'].split('|') if n in merged and n!=a.pack.stem]
 for entry in entries:
  expected=entry['target_metadata']['pack']
  if expected==a.pack.name:entry['target_metadata']['pack']=remote+'/MissingLink-HD-Compatibility.o2r'
  elif not expected.startswith('/'):
   resolved=merged.get(Path(expected).stem)
   assert resolved,f'Expected installed graphics pack is absent: {expected}'
   entry['target_metadata']['pack']=resolved
config={'scratch':remote,'archives':['/sdcard/Unbound-Preview/mods/MissingLink_Unbound.o2r']+packs+[remote+'/MissingLink-HD-Compatibility.o2r'],'entries':entries};
if a.self_contained:
 config['archives']=[config['archives'][0],config['archives'][-1]]+packs
if a.fallback:config['fallback']=a.fallback;config['archives'].insert(0,a.fallback)
if a.code_mod:
 with zipfile.ZipFile(a.code_mod) as z:
  manifest=json.loads(z.read('manifest.json'));binary=z.read(manifest['binaries']['android_arm64'])
 assert binary[:4]==b'\x7fELF' and int.from_bytes(binary[18:20],'little')==183
 (w/'updated-missinglink.so').write_bytes(binary);run('push',w/'updated-missinglink.so',remote+'/updated-missinglink.so');config['code_mod_binary']=remote+'/updated-missinglink.so'
(w/'native-loader-config.json').write_text(json.dumps(config,indent=2)+'\n')
for source,destination in [(w/'native-loader-check.so','native-loader-check.so'),(w/'loader-bootstrap','loader-bootstrap'),(w/'native-loader-config.json','native-loader-config.json'),(a.pack,'MissingLink-HD-Compatibility.o2r')]:run('push',source,remote+'/'+destination)
run('shell','chmod','755',remote+'/loader-bootstrap')
modes=['source']+(['fallback'] if a.fallback else [])+['original']
for mode in modes:
 phase=dict(config);phase['mode']=mode
 if mode=='fallback':phase['archives']=[x for x in config['archives'] if x not in packs]
 if mode=='original':phase['archives']=[x for x in config['archives'] if x not in packs and x!=a.fallback and (not a.self_contained or x!=remote+'/MissingLink-HD-Compatibility.o2r')]
 (w/'native-loader-config.json').write_text(json.dumps(phase,indent=2)+'\n');run('push',w/'native-loader-config.json',remote+'/native-loader-config.json')
 command=shlex.join([remote+'/loader-bootstrap',apk,remote+'/native-loader-check.so',remote+'/native-loader-config.json'])
 path=w/('native-loader-'+mode+'.log')
 with path.open('wb') as log:result=subprocess.run(adb+['shell',command],stdout=log,stderr=log,timeout=90)
 lines=path.read_text(errors='replace').splitlines();summary=[line for line in lines if 'COMPAT_CHECK' in line]
 print('\n'.join(summary or lines[-8:]));assert result.returncode==0,f'Native {mode} check returned {result.returncode}'
