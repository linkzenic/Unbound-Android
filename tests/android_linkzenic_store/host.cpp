#include "soh/soh/ModApi/ModTrust/ModTrust.h"
#include "soh/soh/ModApi/ModStore/StoreAndroidCatalog.h"
#include <ship/resource/archive/Archive.h>
#include <nlohmann/json.hpp>
#include <fstream>
#include <cassert>
#include <iostream>
static std::vector<char> Hex(const std::string& s){std::vector<char> v;for(size_t i=0;i<s.size();i+=2)v.push_back(std::stoi(s.substr(i,2),nullptr,16));return v;}
int main(int argc,char**argv){assert(argc==2);nlohmann::json c;std::ifstream(argv[1])>>c;
 for(auto& t:c["documents"]){auto kind=t["kind"]=="android"?SignedDocumentKind::AndroidCatalog:t["kind"]=="upstream"?SignedDocumentKind::Catalog:SignedDocumentKind::Release;assert(ModTrust_OpenSignedDocument(t["document"],kind).has_value()==t["accepted"].get<bool>());}
 for(auto& t:c["packages"]){Ship::Archive a;for(auto& [name,hex]:t["files"].items())a.Add(name,Hex(hex));auto p=ModTrust_Verify(a);assert((p.state==ModTrustState::Verified)==t["accepted"].get<bool>());}
 auto base=ModStore_ParseCatalog(c["upstream"]);auto android=ModStore_ParseCatalog(c["android"]);assert(base&&android&&base->mods.size()==119&&android->mods.size()==1);
 auto merged=*base;assert(ModStore_MergeAndroidCatalog(merged,*android));assert(merged.mods.size()==119);assert(merged.mods.at("turbo").androidBuild);assert(merged.mods.at("turbo").author=="Skijer");assert(merged.mods.at("turbo").build.url.find("linkzenic/Unbound-Android-Mods/")!=std::string::npos);assert(merged.packs.size()==base->packs.size()+1);
 auto updated=*base;updated.mods.at("turbo").version="999";assert(ModStore_MergeAndroidCatalog(updated,*android));assert(updated.mods.at("turbo").version==android->mods.at("turbo").version);
 auto bad=*android;bad.mods.at("turbo").build.url="https://github.com/linkzenic/Unbound-Android-Mods.evil/releases/download/mods/turbo.o2r";auto untouched=*base;assert(!ModStore_MergeAndroidCatalog(untouched,bad));assert(untouched.mods.at("turbo").build.url==base->mods.at("turbo").build.url);
 std::cout<<"PASS: "<<c["documents"].size()<<" real catalog signature/key-scope cases, "<<c["packages"].size()<<" production package trust cases, 119-entry merge without duplicates, author attribution, Android priority and source-boundary rejection\n";
}
