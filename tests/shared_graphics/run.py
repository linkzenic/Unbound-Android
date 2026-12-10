"""Check read-only shared graphics discovery using the production implementation."""
from pathlib import Path
import argparse,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('--scratch',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[2]
fixture=r'''#include "soh/Enhancements/SharedGraphicsFolder.h"
#include <cassert>
#include <fstream>
#include <set>
int main(int argc,char** argv) {
    namespace fs=std::filesystem;assert(argc==2);fs::path root=argv[1];
    fs::path shared=root/"SOH pack library",own=root/"Unbound mods";
    fs::create_directories(shared/"nested");fs::create_directories(own);
    auto write=[](const fs::path& p){std::ofstream(p)<<"unchanged pack";};
    write(shared/"Texture.otr");write(shared/"Model.O2R");write(shared/"nested"/"HUD.o2r");
    write(shared/"Music.ootrs");write(shared/"download.zip");write(shared/"pending.otr.pending");write(own/"missinglink.o2r");
    auto stamp=fs::last_write_time(shared/"Texture.otr");
    auto files=SharedGraphicsFolder::ListFiles(shared.string(),own.string());
    assert(files.size()==3);assert(std::is_sorted(files.begin(),files.end()));
    std::set<std::string> names;for(const auto& path:files)names.insert(path.filename().string());
    assert(names==std::set<std::string>({"Texture.otr","Model.O2R","HUD.o2r"}));
    assert(SharedGraphicsFolder::ListFiles("",own.string()).empty());
    assert(SharedGraphicsFolder::ListFiles((root/"offline storage").string(),own.string()).empty());
    assert(SharedGraphicsFolder::ListFiles((own/".").string(),own.string()).empty());
    fs::create_directory_symlink(own,root/"own alias");
    assert(SharedGraphicsFolder::ListFiles((root/"own alias").string(),own.string()).empty());
    fs::create_directory_symlink(shared,shared/"nested"/"loop");
    assert(SharedGraphicsFolder::ListFiles(shared.string(),own.string()).size()==3);
    assert(fs::last_write_time(shared/"Texture.otr")==stamp);
    std::string contents;std::getline(std::ifstream(shared/"Texture.otr"),contents);assert(contents=="unchanged pack");
    assert(SharedGraphicsFolder::IsCodeResource("bin/android_arm64/test.so"));
    assert(!SharedGraphicsFolder::IsCodeResource("alt/objects/link/texture"));
    assert(!SharedGraphicsFolder::IsCodeResource("objects/bin/texture"));
}
'''
# Keep the stream alive for getline (C++ does not bind a temporary stream to an lvalue reference).
fixture=fixture.replace('std::getline(std::ifstream(shared/"Texture.otr"),contents);','std::ifstream input(shared/"Texture.otr");std::getline(input,contents);')
a.scratch.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=a.scratch,prefix='shared-graphics-') as d:
    d=Path(d);(d/'fixture.cpp').write_text(fixture)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',f'-I{r/"soh"}',str(d/'fixture.cpp'),'-o',str(d/'fixture')],check=True)
    subprocess.run([str(d/'fixture'),str(d)],check=True)
print('Passed: shared texture/model discovery, unavailable storage, self-folder aliases, symlink loops, supported formats, code-resource identification and unchanged source packs under ASan/UBSan.')
