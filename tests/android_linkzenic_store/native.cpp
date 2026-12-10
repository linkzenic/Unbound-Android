#ifdef NDEBUG
#undef NDEBUG
#endif
#include "soh/soh/ModApi/ModTrust/ModTrust.h"
#include "soh/soh/ModApi/ModStore/StoreAndroidCatalog.h"
#include "soh/soh/ModApi/ModStore/StorePackage.h"
#include <ship/Context.h>
#include <ship/resource/archive/O2rArchive.h>
#include <nlohmann/json.hpp>
#include <cassert>
#include <fstream>
#include <iostream>
static std::string Read(const std::string& path){std::ifstream f(path,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
#include "pipeline_fixture.generated.h"
extern "C" int VerifyCompatibility(const char* config){
 try{
 auto c=nlohmann::json::parse(Read(config));Ship::Context::SetAndroidDataRootPath(c.at("scratch"));auto ctx=Ship::Context::CreateUninitializedInstance("Android Store Check","android-store-check","config.json");assert(ctx->InitConfiguration()&&ctx->InitConsoleVariables()&&ctx->InitResourceManager({}, {},64));
 auto own=Read(c.at("android"));auto upstream=Read(c.at("upstream"));auto a=ModTrust_OpenSignedDocument(own,SignedDocumentKind::AndroidCatalog);auto u=ModTrust_OpenSignedDocument(upstream,SignedDocumentKind::Catalog);assert(a&&u);assert(!ModTrust_OpenSignedDocument(own,SignedDocumentKind::Catalog));assert(!ModTrust_OpenSignedDocument(upstream,SignedDocumentKind::AndroidCatalog));assert(!ModTrust_OpenSignedDocument(own,SignedDocumentKind::Release));
 auto corrupt=nlohmann::json::parse(own);corrupt["payload"]=corrupt["payload"].get<std::string>()+" ";assert(!ModTrust_OpenSignedDocument(corrupt.dump(),SignedDocumentKind::AndroidCatalog));
 auto merged=ModStore_ParseCatalog(*u);auto android=ModStore_ParseCatalog(*a);assert(merged&&android&&ModStore_MergeAndroidCatalog(*merged,*android));assert(merged->mods.size()==119&&merged->mods.at("turbo").androidBuild&&merged->mods.at("turbo").author=="Skijer");
 for(const auto& p:c.at("packages")){Ship::O2rArchive archive(p.at("path").get<std::string>());archive.Load();assert(!archive.ListFiles()->empty());assert(ModTrust_Verify(archive).state==ModTrustState::Verified);auto error=ModStore_AndroidPackageError(p.at("path"));assert(error.empty()==p.at("accepted").get<bool>());}
 StorePipelineFixture::Verify(c);Ship::Context::DestroyInstance();std::cout<<"LINKZENIC_ANDROID_NATIVE passed: published feed/package signatures through actual APK32 engine and ZIP archive, cross-key/tamper rejection, one Turbo entry among 119, attribution, Android package staging and desktop rejection\n";return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
