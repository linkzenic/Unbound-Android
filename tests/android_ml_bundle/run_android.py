"""Test actual APK bundle installation and automatic native ordering without touching gameplay."""
from pathlib import Path
import argparse,subprocess,json,shlex,zipfile,io,struct,os
p=argparse.ArgumentParser();p.add_argument('--apk',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--adb',required=True);p.add_argument('--serial',required=True);p.add_argument('--outputs',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2];w=a.scratch;w.mkdir(parents=True,exist_ok=True);sdk=Path(os.environ.get('ANDROID_SDK_ROOT',os.environ.get('ANDROID_HOME',str(Path(a.adb).resolve().parents[1]))));jdk=Path('/Applications/Android Studio.app/Contents/jbr/Contents/Home');env=dict(os.environ,JAVA_HOME=str(jdk));adb=[a.adb,'-s',a.serial]
def run(*args):return subprocess.check_output(adb+list(map(str,args)),stderr=subprocess.STDOUT)
remote='/data/local/tmp/unbound-bundle-runtime';remote_apk='/data/local/tmp/unbound-bundle-validation.apk';remote_dex='/data/local/tmp/unbound-bundle-probe.jar'
assert subprocess.run(adb+['shell','test','-e',remote],stdout=subprocess.DEVNULL).returncode!=0,'Test folder already exists'
classes=w/'probe-classes';classes.mkdir(exist_ok=True)
subprocess.run([str(jdk/'bin/javac'),'--release','8','-d',str(classes),str(root/'Android/app/src/main/java/com/dishii/soh/BundledMlAssets.java'),str(Path(__file__).with_name('BundleApkProbe.java'))],check=True)
android_jars=sorted((sdk/'platforms').glob('android-*/android.jar'));dex=w/'probe.jar'
subprocess.run([str(jdk/'bin/java'),'-cp',str(sdk/'build-tools/36.0.0/lib/d8.jar'),'com.android.tools.r8.D8','--min-api','24','--lib',str(android_jars[-1]),'--output',str(dex)]+[str(p) for p in classes.rglob('*.class')],check=True,env=env)
run('push',a.apk,remote_apk);run('push',dex,remote_dex)
probe=run('shell','dalvikvm','-cp',remote_dex,'com.dishii.soh.BundleApkProbe',remote_apk,remote).decode();(w/'android-installer.log').write_text(probe);print('\n'.join(x for x in probe.splitlines() if 'ML_BUNDLE_' in x))
index=run('exec-out','cat',remote+'/.bundled-mods/installed.tsv').decode();(w/'installed.tsv').write_text(index)
# Compile the same native probe used by the earlier texture audits, linking to this build.
cache=root/'Android/app/.cxx/Debug/4673381m/arm64-v8a';commands=json.loads((cache/'compile_commands.json').read_text());args=shlex.split(next(c['command'] for c in commands if c['file'].endswith('/mod_menu.cpp')));keep=[args[0]]
for i,x in enumerate(args[1:],1):
 if x.startswith(('-D','-I','--target=','--sysroot=')):keep.append(x)
 if x=='-isystem':keep.extend([x,args[i+1]])
libs=root/'Android/app/build/intermediates/stripped_native_libs/debug/stripDebugDebugSymbols/out/lib/arm64-v8a';native=w/'native-check.so';bootstrap=w/'loader-bootstrap';source=root/'tests/missing_link_hd_compat'
with (w/'native-build.log').open('w') as log:subprocess.run(keep+['-std=c++20','-shared','-fPIC',str(source/'native_loader_check.cpp'),'-L'+str(libs),'-lsoh','-Wl,--allow-shlib-undefined','-o',str(native)],check=True,stdout=log,stderr=log)
subprocess.run([str(Path(args[0]).with_name('aarch64-linux-android24-clang')),str(source/'loader_bootstrap.c'),'-ldl','-o',str(bootstrap)],check=True)
run('push',native,remote+'/native-check.so');run('push',bootstrap,remote+'/loader-bootstrap');run('shell','chmod','755',remote+'/loader-bootstrap')
with zipfile.ZipFile(a.apk) as z:
 data=z.read('assets/unbound-ml/missinglink.o2r')
 with zipfile.ZipFile(io.BytesIO(data)) as mod:
  manifest=json.loads(mod.read('manifest.json'));binary=mod.read(manifest['binaries']['android_arm64']);(w/'updated-missinglink.so').write_bytes(binary)
run('push',w/'updated-missinglink.so',remote+'/updated-missinglink.so')
entries=[]
for name in ['missing-link-hd-mapping-review.json','missing-link-reloaded-mapping-review.json','missing-link-remaining-hd-mapping-review.json']:
 entries.extend(e for e in json.loads((a.outputs/name).read_text())['review'] if e['status']=='mapped')
# Also verify the bundled logo and both approved credit images.
world_path=a.outputs.parent/'work/unbound/base/MissingLink_Unbound.o2r'
with zipfile.ZipFile(world_path) as world,zipfile.ZipFile(a.outputs/'Unbound-HD-UI.o2r') as ui:
 for n in ui.namelist():
  if not n.startswith('alt/'):continue
  src=n[4:];original=world.read(src);kind,ow,oh=struct.unpack_from('<III',original,64);data=ui.read(n);kind,wd,ht=struct.unpack_from('<III',data,64)
  entries.append({'source':src,'target':src,'original':{'width':ow,'height':oh},'target_metadata':{'pack':'Unbound-HD-UI.o2r','width':wd,'height':ht}})
current=json.loads(run('exec-out','cat','/sdcard/Unbound-Preview/shipofharkinian.json'));settings=current['CVars']['gSettings'];folder=settings['SharedGraphicsFolder'];files=run('shell','ls',folder).decode().splitlines();paths={Path(n).stem:folder+'/'+n for n in files if Path(n).suffix.lower() in ['.o2r','.otr']};own='/sdcard/Unbound-Preview/mods';paths.update({Path(n).stem:own+'/'+n for n in run('shell','ls',own).decode().splitlines() if n.endswith(('.o2r','.otr'))})
base={'scratch':remote,'bundle_base_archives':[own+'/MissingLink_Unbound.o2r'],'bundle_index':remote+'/.bundled-mods/installed.tsv','bundle_user_order':[n for n in settings['EnabledMods'].split('|') if n!='MissingLink_Unbound'],'bundle_user_paths':paths,'archives':[],'entries':entries,'code_mod_binary':remote+'/updated-missinglink.so'}
results=[]
for mode in ['source','bundled-only','original']:
 config=dict(base);config['mode']=mode
 if mode=='source':config['require_reloaded_first']=True
 if mode=='bundled-only':config['bundle_user_order']=[];config['bundle_user_paths']={}
 if mode=='original':config.pop('bundle_index');config['archives']=config['bundle_base_archives']
 local=w/'config.json';local.write_text(json.dumps(config));run('push',local,remote+'/probe.json');logpath=w/('native-'+mode+'.log')
 with logpath.open('wb') as log:result=subprocess.run(adb+['shell',remote+'/loader-bootstrap',remote_apk,remote+'/native-check.so',remote+'/probe.json'],stdout=log,stderr=log,timeout=120)
 lines=logpath.read_text(errors='replace').splitlines();interesting=[line for line in lines if any(s in line for s in ['COMPAT_CHECK','BUNDLE_ORDER_CHECK','CODEMOD_LINK_'])];print('\n'.join(interesting));assert result.returncode==0,f'Native {mode} failed; see {logpath}'
 results.append(json.loads(next(line.split('COMPAT_CHECK ',1)[1] for line in lines if line.startswith('COMPAT_CHECK '))))
(w/'result.json').write_text(json.dumps({'android_installer':'passed','entries':len(entries),'phases':results,'apk':str(a.apk),'code_mod_link':'passed against candidate APK without ModInit','game_not_restarted':True},indent=2)+'\n')
