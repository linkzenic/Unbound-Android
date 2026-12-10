"""Exercise Android HTTPS and the production store pipeline in isolated device storage.

Requires a matching built debug APK/engine and the existing Android build cache.
Never installs the APK or writes the user's mods, configuration, or saves.
"""
import argparse, hashlib, json, os, pathlib, re, shlex, subprocess, zipfile

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--apk',type=pathlib.Path,required=True)
p.add_argument('--scratch',type=pathlib.Path,required=True)
p.add_argument('--serial',required=True)
p.add_argument('--sdk',type=pathlib.Path,default=pathlib.Path.home()/'Library/Android/sdk')
p.add_argument('--jdk',type=pathlib.Path,default=pathlib.Path(os.environ.get('JAVA_HOME','/Applications/Android Studio.app/Contents/jbr/Contents/Home')))
a=p.parse_args();r=pathlib.Path(__file__).resolve().parents[2];w=a.scratch.resolve();w.mkdir(parents=True,exist_ok=True)
sdk=a.sdk;adb=[str(sdk/'platform-tools/adb'),'-s',a.serial];remote='/data/local/tmp/unbound-neistore-validation'
def run(args,**kw):return subprocess.run(list(map(str,args)),check=True,**kw)
def shell(*args):return subprocess.check_output(adb+['shell',*map(str,args)],stderr=subprocess.STDOUT,text=True)
def push(path,name):run(adb+['push',str(path),remote+'/'+name],capture_output=True)
assert subprocess.run(adb+['shell','test','-e',remote],capture_output=True).returncode!=0,'Validation folder already exists'
classes=w/'classes';classes.mkdir(exist_ok=True);android_jar=sdk/'platforms/android-31/android.jar'
java=[a.jdk/'bin/java'];javac=[a.jdk/'bin/javac','--release','8','-cp',android_jar,'-d',classes]
run(javac+[r/'Android/app/src/main/java/com/dishii/soh/ModStoreHttp.java',r/'tests/android_store/ModStoreHttpTest.java',r/'tests/android_store/ModStoreHttpProbe.java'],capture_output=True)
run(java+['-cp',classes,'com.dishii.soh.ModStoreHttpTest',w])
run(java+['-cp',sdk/'build-tools/36.0.0/lib/d8.jar','com.android.tools.r8.D8','--min-api','24','--lib',android_jar,'--output',w/'probe.jar',*classes.rglob('*.class')],capture_output=True)
source=(r/'soh/soh/ModApi/ModStore/ModStore.cpp').read_text()
def function(name):
 m=re.search(r'^(?:bool|fs::path) '+name+r'\(',source,re.M);assert m,name
 start=m.start();end=source.index('{',start)+1;depth=1
 while depth:
  if source[end]=='{':depth+=1
  elif source[end]=='}':depth-=1
  end+=1
 return source[start:end]
fixture=(r/'tests/android_store/pipeline_fixture.cpp.in').read_text()
for key,name in [('PACKAGE_PATH','PackagePath'),('STORE_DIRECTORY','StoreDirectory'),('DOWNLOAD_PACKAGE','DownloadPackage'),('NEEDS_DOWNLOAD','NeedsDownload')]:fixture=fixture.replace('@'+key+'@',function(name))
fixture=fixture.replace('ModStore_HttpsDownload(', 'FakeDownload(').replace('ModStore_ModsDirectory()', 'FixtureModsDirectory()')
(w/'pipeline_fixture.generated.h').write_text(fixture)
cache=max((r/'Android/app/.cxx/Debug').glob('*/arm64-v8a/compile_commands.json'),key=lambda f:f.stat().st_mtime)
commands=json.loads(cache.read_text());args=shlex.split(next(c['command'] for c in commands if c['file'].endswith('/mod_menu.cpp')));keep=[args[0]]
for i,x in enumerate(args[1:],1):
 if x.startswith(('-D','-I','--target=','--sysroot=')):keep.append(x)
 if x=='-isystem':keep.extend([x,args[i+1]])
libs=r/'Android/app/build/intermediates/stripped_native_libs/debug/stripDebugDebugSymbols/out/lib/arm64-v8a'
with (w/'native-build.log').open('w') as log:run(keep+['-std=c++20','-shared','-fPIC','-I'+str(r),'-I'+str(w),r/'tests/android_store/native_check.cpp','-L'+str(libs),'-lsoh','-Wl,--allow-shlib-undefined','-o',w/'check.so'],stdout=log,stderr=log)
run([pathlib.Path(args[0]).with_name('aarch64-linux-android24-clang'),r/'tests/missing_link_hd_compat/loader_bootstrap.c','-ldl','-o',w/'bootstrap'])
run(adb+['shell','mkdir',remote],capture_output=True)
try:
 for name,path in [('probe.jar',w/'probe.jar'),('candidate.apk',a.apk),('check.so',w/'check.so'),('bootstrap',w/'bootstrap')]:push(path,name)
 def fetch(url,name,limit,catalog=False):
  output=shell('dalvikvm','-cp',remote+'/probe.jar','com.dishii.soh.ModStoreHttpProbe',url,remote+'/'+name,str(limit),*(['catalog'] if catalog else []));print(output.strip());return output
 network=fetch('https://github.com/skijer/Shipwright/releases/download/mods/catalog.json','catalog.json',4194304,True)
 run(adb+['pull',remote+'/catalog.json',str(w/'catalog.json')],capture_output=True)
 mods=json.loads(json.loads((w/'catalog.json').read_text())['payload'])['mods'];build=mods['childshield']['build'];fetch(build['url'],'published.o2r',build['size'])
 run(adb+['pull',remote+'/published.o2r',str(w/'published.o2r')],capture_output=True)
 with zipfile.ZipFile(w/'published.o2r') as z:
  manifest=json.loads(z.read('manifest.json'));accepted='binaries' not in manifest or 'android_arm64' in manifest['binaries']
 with zipfile.ZipFile(a.apk) as z:(w/'android.o2r').write_bytes(z.read('assets/unbound-ml/missinglink.o2r'))
 with zipfile.ZipFile(w/'portable.o2r','w') as z:z.writestr('textures/test','portable asset fixture')
 with zipfile.ZipFile(w/'desktop.o2r','w') as z:z.writestr('manifest.json',json.dumps({'name':'desktop','binaries':{'windows_x64':'bin/test.dll'}}));z.writestr('bin/test.dll','MZ desktop fixture')
 with zipfile.ZipFile(w/'wrong.o2r','w') as z:z.writestr('manifest.json',json.dumps({'name':'wrong','binaries':{'android_arm64':'bin/wrong.so'}}));z.writestr('bin/wrong.so','MZ not ARM64')
 with zipfile.ZipFile(w/'bad-manifest.o2r','w') as z:z.writestr('manifest.json','[]')
 (w/'bad-archive.o2r').write_text('not an archive')
 packages=[{'path':remote+'/published.o2r','accepted':accepted,'hash':build['hash']}]
 for name,ok in [('android',True),('portable',True),('desktop',False),('wrong',False),('bad-manifest',False),('bad-archive',False)]:push(w/(name+'.o2r'),name+'.o2r');packages.append({'path':remote+'/'+name+'.o2r','accepted':ok})
 config={'catalog':remote+'/catalog.json','scratch':remote,'packages':packages};(w/'config.json').write_text(json.dumps(config));push(w/'config.json','config.json');shell('chmod','755',remote+'/bootstrap')
 native=shell(remote+'/bootstrap',remote+'/candidate.apk',remote+'/check.so',remote+'/config.json');(w/'native-validation.log').write_text(native);print(native.strip())
 (w/'result.json').write_text(json.dumps({'android_https':'passed','signed_catalog_mods':len(mods),'native_signature_package_pipeline':'passed','apk_sha256':hashlib.sha256(a.apk.read_bytes()).hexdigest(),'live_app_untouched':True},indent=2)+'\n')
finally:
 shell('rm','-rf',remote)
