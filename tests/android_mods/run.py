"""Check Android native-mod loading failures, ABI selection and real NDK packaging."""
import argparse,json,re,subprocess,tempfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--ndk',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[2];a.scratch.mkdir(parents=True,exist_ok=True)
source=(root/'soh/soh/ModApi/AndroidModLibrary.cpp').read_text()
source='\n'.join(line for line in source.splitlines() if not line.startswith('#include') and line not in ['#ifdef __ANDROID__','#endif'])
loader=(root/'soh/soh/ModApi/ModLoader.cpp').read_text();start=loader.index('const char* GetPlatformKey() {');end=loader.index('\n}',start)+2;platform=loader[start:end]
fixture=r'''
#include <vector>
#include <string>
#include <cstdint>
#include <cerrno>
#include <cassert>
#include <cstring>
#include <sys/types.h>
enum{__NR_memfd_create=1234,MFD_CLOEXEC=1,MFD_ALLOW_SEALING=2,F_ADD_SEALS=100,F_SEAL_WRITE=8,F_SEAL_GROW=4,F_SEAL_SHRINK=2,F_SEAL_SEAL=1,ANDROID_DLEXT_USE_LIBRARY_FD=16,RTLD_NOW=2,RTLD_LOCAL=0};
struct android_dlextinfo{uint64_t flags;int library_fd;};
static int mode,creates,closes,loads,seals,writes;static size_t largest;static std::vector<char> captured;static std::string filename;
static long FakeSyscall(long call,const char* name,int flags){assert(call==__NR_memfd_create);assert(!strcmp(name,"unbound-mod"));assert(flags==(MFD_CLOEXEC|MFD_ALLOW_SEALING));creates++;return mode==1?-1:17;}
static ssize_t FakeWrite(int fd,const void* data,size_t n){
 assert(fd==17&&n);writes++;if(n>largest)largest=n;
 if(mode==2){errno=EIO;return -1;}if(mode==3)return 0;
 if(mode==4&&writes==1){errno=EINTR;return -1;}
 size_t count=(mode==4&&n>3)?3:n;const char* bytes=(const char*)data;captured.insert(captured.end(),bytes,bytes+count);return count;
}
static int FakeClose(int fd){assert(fd==17);closes++;return 0;}
static int FakeFcntl(int fd,int op,int flags){assert(fd==17&&op==F_ADD_SEALS);assert(flags==(F_SEAL_WRITE|F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL));seals++;return mode==5?-1:0;}
static void* FakeDlopen(const char* name,int flags,const android_dlextinfo* info){assert(info->flags==ANDROID_DLEXT_USE_LIBRARY_FD&&info->library_fd==17&&closes==0&&seals==1);assert(flags==(RTLD_NOW|RTLD_LOCAL));loads++;filename=name;return mode==6?nullptr:(void*)0x1234;}
#define syscall FakeSyscall
#define write FakeWrite
#define close FakeClose
#define fcntl FakeFcntl
#define android_dlopen_ext FakeDlopen
@SOURCE@
#undef syscall
#undef write
#undef close
#undef fcntl
#undef android_dlopen_ext
#pragma push_macro("__ANDROID__")
#pragma push_macro("__aarch64__")
#undef __ANDROID__
#undef __aarch64__
#define __ANDROID__ 1
#define __aarch64__ 1
namespace arm64 {
@PLATFORM@
}
#undef __aarch64__
namespace unsupported {
@PLATFORM@
}
#pragma pop_macro("__aarch64__")
#pragma pop_macro("__ANDROID__")
static void reset(int selected){mode=selected;creates=closes=loads=seals=writes=0;largest=0;captured.clear();filename.clear();}
int main(){
 assert(!strcmp(arm64::GetPlatformKey(),"android_arm64"));assert(unsupported::GetPlatformKey()==nullptr);
 std::vector<char> image={'E','L','F',(char)0xff,0,'a','b','c','d','e'};
 reset(0);assert(ModLoader_LoadAndroidLibrary({})==nullptr&&creates==0&&closes==0);
 for(int scenario=0;scenario<7;scenario++){
  reset(scenario);void* handle=ModLoader_LoadAndroidLibrary(image);
  assert((handle!=nullptr)==(scenario==0||scenario==4));assert(creates==1&&closes==(scenario==1?0:1));
  if(scenario==0||scenario==4||scenario==6){assert(captured==image&&loads==1&&filename.find("unbound-mod-")==0);}
  if(scenario==4)assert(writes>2);
 }
 reset(0);std::vector<char> large(1024*1024+37,'x');assert(ModLoader_LoadAndroidLibrary(large));assert(captured==large&&writes==2&&largest==1024*1024&&closes==1);
 return 0;
}
'''.replace('@SOURCE@',source).replace('@PLATFORM@',platform)
with tempfile.TemporaryDirectory(dir=a.scratch,prefix='android-mods-') as d:
    d=Path(d);(d/'test.cpp').write_text(fixture)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(d/'test.cpp'),'-o',str(d/'test')],check=True);subprocess.run([str(d/'test')],check=True)
    tool=a.ndk/'toolchains/llvm/prebuilt/darwin-x86_64/bin'
    subprocess.run([str(tool/'aarch64-linux-android24-clang++'),'-std=c++20','-c',str(root/'soh/soh/ModApi/AndroidModLibrary.cpp'),'-o',str(d/'loader.o')],check=True)
    mod=d/'probe';mod.mkdir();(mod/'manifest.json').write_text(json.dumps({'name':'android-mod-probe','version':'1'}))
    (mod/'probe.c').write_text('void ModSetApi(const void* api) {}\nconst void* ModGetRequirements(void) { return 0; }\nvoid ModInit(void) {}\n')
    binary=d/'probe.so';subprocess.run([str(tool/'aarch64-linux-android24-clang'),'-shared','-fPIC','-Wl,-z,max-page-size=16384',str(mod/'probe.c'),'-o',str(binary)],check=True)
    data=binary.read_bytes();assert data[:5]==b'\x7fELF\x02' and int.from_bytes(data[18:20],'little')==183
    symbols=subprocess.check_output([str(tool/'llvm-readelf'),'--dyn-syms',str(binary)],text=True)
    assert all(re.search(r'\b'+name+r'\b',symbols) for name in ['ModSetApi','ModGetRequirements','ModInit'])
    package=d/'probe.o2r';subprocess.run(['python3',str(root/'mod-sdk/tools/pack_mod.py'),'--mod-directory',str(mod),'--binary',str(binary),'--platform','android_arm64','--output',str(package)],check=True,capture_output=True)
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None;manifest=json.loads(z.read('manifest.json'));path=manifest['binaries']['android_arm64'];assert path=='bin/android_arm64/probe.so' and z.read(path)==data
print('Passed: Android ABI selection; sealed native image loading, partial/EINTR writes and all FD failure paths under ASan/UBSan; real NDK loader compilation and ARM64 .o2r probe packaging.')
