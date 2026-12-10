#include "soh/soh/ModApi/ModStore/StorePackage.h"
#include "soh/soh/ModApi/ModStore/StoreCatalog.h"
#include "soh/soh/ModApi/ModTrust/ModTrust.h"
#include <nlohmann/json.hpp>
#include <fstream>
#include <iostream>
#include <stdexcept>

static std::string Read(const std::string& path) {
    std::ifstream input(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(input),std::istreambuf_iterator<char>()};
}
#include "pipeline_fixture.generated.h"
extern "C" int VerifyCompatibility(const char* config) {
    try {
        const auto c=nlohmann::json::parse(Read(config));
        const auto document=Read(c.at("catalog"));
        auto signedPayload=ModTrust_OpenSignedDocument(document,SignedDocumentKind::Catalog);
        if(!signedPayload)throw std::runtime_error("Actual catalog signature failed");
        auto catalog=ModStore_ParseCatalog(*signedPayload);
        if(!catalog||catalog->mods.empty())throw std::runtime_error("Actual catalog parse failed");
        auto tampered=nlohmann::json::parse(document);tampered["payload"]=tampered["payload"].get<std::string>()+" ";
        if(ModTrust_OpenSignedDocument(tampered.dump(),SignedDocumentKind::Catalog))throw std::runtime_error("Tampered signature accepted");
        for(const auto& p:c.at("packages")) {
            const std::string path=p.at("path");
            if(p.contains("hash") && ModTrust_HashFile(path)!=p.at("hash"))throw std::runtime_error("Streaming hash mismatch");
            const auto error=ModStore_AndroidPackageError(path);
            if(error.empty()!=p.at("accepted").get<bool>())throw std::runtime_error(path+": "+error);
        }
        StorePipelineFixture::Verify(c);
        std::cout<<"ANDROID_STORE_NATIVE passed: signed catalog ("<<catalog->mods.size()<<" mods), tamper rejection, streamed package hashes, portable/ARM64 acceptance and desktop/malformed rejection\n";
        return 0;
    }catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}
}
