#include "soh/soh/Enhancements/BundledMlGraphics.h"
#include <cassert>
#include <iostream>
using namespace BundledMlGraphics;
int main(int argc,char** argv){
 auto root=std::filesystem::path(argv[1])/"ml-policy-fixture";std::filesystem::create_directories(root/".bundled-mods/packs");std::filesystem::create_directories(root/"mods");auto index=root/".bundled-mods/installed.tsv";
 std::ofstream(root/"mods/A.o2r")<<"fixture";std::ofstream(root/"mods/B.o2r")<<"fixture";std::ofstream(root/"mods/missinglink.o2r")<<"fixture";
 auto write=[&](std::string rows){std::ofstream(index)<<"unbound-ml-v1\t"<<std::string(64,'a')<<"\n"<<rows;};
 write("20\tgraphics\tB\tmods/B.o2r\tx\t7\tuser\n10\tgraphics\tA\tmods/A.o2r\tx\t7\tuser\n50\tcode\tmissinglink\tmods/missinglink.o2r\tx\t7\tuser\n");auto packs=Read(index);assert(packs.size()==3&&packs[0].name=="A");
 assert((Order({},packs)==std::vector<std::string>{"A","B","missinglink"}));
 std::vector<std::string> before={"Djipi","B","OoT_Reloaded_v11.0.0_HD","World","missinglink","A","Custom3DS"};auto ordered=Order(before,packs);assert((ordered==std::vector<std::string>{"OoT_Reloaded_v11.0.0_HD","A","B","Djipi","World","missinglink","Custom3DS"}));assert(Order(ordered,packs)==ordered);
 assert(!IsReloaded("OoT_Reloaded_Compatibility")&&!IsReloaded("OoT Reloaded HD Addon"));
 assert(IsReloaded("OoT Reloaded 4K")&&!IsReloaded("My OoT Reloaded Addon"));assert((Order({"3DS","OoT_Reloaded_HD","OoT Reloaded 4K"},packs)==std::vector<std::string>{"OoT_Reloaded_HD","OoT Reloaded 4K","A","B","3DS","missinglink"}));
 assert(Order(before,{})==before);
 // The editable menu is a view; mounting/persistence retain hidden support.
 auto managed=packs;managed[0].origin="bundled";managed[1].origin="reused";
 managed[2].origin="bundled:previous-distributed-hash";
 const auto editable=UserEditable(ordered,managed);
 assert((editable==std::vector<std::string>{"OoT_Reloaded_v11.0.0_HD","Djipi","World","Custom3DS"}));
 assert(MergeUserOrder(ordered,editable,managed)==ordered);
 const auto edited=std::vector<std::string>{"OoT_Reloaded_v11.0.0_HD","Custom3DS","World","Djipi"};
 auto merged=MergeUserOrder(ordered,edited,managed);
 assert(UserEditable(merged,managed)==edited);
 assert(Order(merged,managed)==merged);
 assert((MergeUserOrder(ordered,{},managed)==std::vector<std::string>{"A","B","missinglink"}));
 assert(UserEditable(before,{})==before);
 assert(MergeUserOrder(before,{"Custom3DS","Djipi"},{})==std::vector<std::string>({"Custom3DS","Djipi"}));
 managed[0].origin="user";
 assert(!IsManaged(managed[0]));
 const auto withOverride=UserEditable(ordered,managed);
 assert(std::find(withOverride.begin(),withOverride.end(),"A")!=withOverride.end());
 assert(MergeUserOrder(ordered,withOverride,managed)==ordered);
 // The on-device download is hidden/automatic like included compatibility,
 // while optional 3DS/user graphics still load above it.
 managed.push_back({45,"graphics","MissingLink-Downloaded-HD",root/".downloaded-mods/pack.o2r","bundled"});
 auto downloaded=Order({"OoT_Reloaded_HD","Custom3DS"},managed);
 auto dl=std::find(downloaded.begin(),downloaded.end(),"MissingLink-Downloaded-HD");
 assert(dl!=downloaded.end() && dl<std::find(downloaded.begin(),downloaded.end(),"Custom3DS"));
 auto visible=UserEditable(downloaded,managed);
 assert(std::find(visible.begin(),visible.end(),"MissingLink-Downloaded-HD")==visible.end());
 assert(MergeUserOrder(downloaded,visible,managed)==downloaded);
 assert(packs[0].origin=="user");
 write("10\tgraphics\tA\tmods/../Save/A.o2r\tx\t7\tuser\n");assert(Read(index).empty());write("10\tgraphics\tA\tmods/absent/A.o2r\tx\t7\tuser\n");assert(Read(index).empty());write("10\tgraphics\tA\tmods/A.o2r\tx\t7\tuser\n10\tgraphics\tA\tmods/A.o2r\tx\t7\tuser\n");assert(Read(index).empty());
 std::ofstream(index)<<"interrupted";assert(Read(index).empty());std::filesystem::remove_all(root);std::cout<<"ML_BUNDLE_POLICY passed under ASan/UBSan: automatic enablement, fallback priority, user order, menu filtering/merge/custom overrides, idempotence, malformed/missing state\n";
}
