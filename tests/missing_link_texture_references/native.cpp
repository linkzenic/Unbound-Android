#include <libultraship/libultraship.h>
#include <fast/resource/factory/TextureFactory.h>
#include <fast/resource/ResourceType.h>
#include <fast/resource/type/Texture.h>
#include <nlohmann/json.hpp>
#include <fstream>
#include <iostream>
#include <cstring>
#include <stdexcept>
static void require(bool ok,const std::string& what){if(!ok)throw std::runtime_error(what);}
extern "C" int VerifyCompatibility(const char* config){
 try{
  nlohmann::json c;std::ifstream(config)>>c;
  Ship::Context::SetAndroidDataRootPath(c.at("scratch"));
  auto ctx=Ship::Context::CreateUninitializedInstance("Reference pack test","reference-pack-test","config.json");
  require(ctx&&ctx->InitConfiguration()&&ctx->InitConsoleVariables(),"context init");
  require(ctx->InitResourceManager(c.at("archives").get<std::vector<std::string>>(),{},64),"archive init");
  auto rm=ctx->GetResourceManager();auto loader=rm->GetResourceLoader();
  loader->RegisterResourceFactory(std::make_shared<Fast::ResourceFactoryBinaryTextureV0>(),RESOURCE_FORMAT_BINARY,"Texture",static_cast<uint32_t>(Fast::ResourceType::Texture),0);
  loader->RegisterResourceFactory(std::make_shared<Fast::ResourceFactoryBinaryTextureV1>(),RESOURCE_FORMAT_BINARY,"Texture",static_cast<uint32_t>(Fast::ResourceType::Texture),1);
  auto texture=[&](const std::string&p){return std::dynamic_pointer_cast<Fast::Texture>(rm->LoadResourceProcess(p));};
  rm->SetAltAssetsEnabled(true);size_t mapped=0,fallback=0,directOverrides=0;
  for(const auto&e:c.at("entries")){
   std::string source=e.at("source"),target=e.at("target");
   auto alias=texture(e.value("alternate_load_path",source));require(alias!=nullptr,"source load: "+source);
   if(c.value("expect_fallback",false)){
    require(alias->Width==e.at("original").at("width")&&alias->Height==e.at("original").at("height"),"original fallback: "+source);fallback++;continue;
   }
   auto actual=texture("alt/"+target);require(actual!=nullptr,"target load: "+target);
   auto am=rm->GetArchiveManager();
   if(!e.contains("alternate_load_path")&&am->GetArchiveFromFile("alt/"+source)&&am->GetFilePriority("alt/"+source)>am->GetFilePriority("alt/"+source+".meta")){
    auto raw=rm->LoadFileProcess("alt/"+source);require(raw&&raw->Buffer->size()>=80,"direct override read");
    const auto& bytes=*raw->Buffer;require(std::memcmp(bytes.data()+4,"XETO",4)==0,"direct override header");
    auto read32=[&](size_t pos){uint32_t v;std::memcpy(&v,bytes.data()+pos,4);return v;};
    auto readFloat=[&](size_t pos){float v;std::memcpy(&v,bytes.data()+pos,4);return v;};
    auto version=read32(8);require(version<=1,"direct override version");
    auto direct=std::make_shared<Fast::Texture>(std::make_shared<Ship::ResourceInitData>());
    direct->Type=static_cast<decltype(direct->Type)>(read32(64));direct->Width=read32(68);direct->Height=read32(72);
    direct->Flags=version?read32(76):0;direct->HByteScale=version?readFloat(80):1;direct->VPixelScale=version?readFloat(84):1;
    direct->ImageDataSize=read32(version?88:76);direct->mImageBuffer=raw->Buffer;direct->ImageData=reinterpret_cast<uint8_t*>(raw->Buffer->data()+(version?92:80));
    actual=direct;directOverrides++;
   }
   if(!(alias->Width==actual->Width&&alias->Height==actual->Height&&alias->Type==actual->Type&&alias->Flags==actual->Flags&&alias->HByteScale==actual->HByteScale&&alias->VPixelScale==actual->VPixelScale)){
    std::cerr<<"DETAIL "<<source<<" -> "<<target<<" alias "<<alias->Width<<"x"<<alias->Height<<" type "<<(int)alias->Type<<" flags "<<alias->Flags<<" scales "<<alias->HByteScale<<","<<alias->VPixelScale<<" expected "<<actual->Width<<"x"<<actual->Height<<" type "<<(int)actual->Type<<" flags "<<actual->Flags<<" scales "<<actual->HByteScale<<","<<actual->VPixelScale<<" priorities source="<<am->GetFilePriority("alt/"+source)<<" meta="<<am->GetFilePriority("alt/"+source+".meta")<<" target="<<am->GetFilePriority("alt/"+target)<<std::endl;
    throw std::runtime_error("target header: "+source);
   }
   require(alias->ImageDataSize==actual->ImageDataSize&&std::memcmp(alias->ImageData,actual->ImageData,actual->ImageDataSize)==0,"target pixels: "+source);mapped++;
  }
  std::cout<<"TEXTURE_REFERENCES passed: mode="<<c.at("mode")<<" mapped="<<mapped<<" direct_user_overrides="<<directOverrides<<" safe_original_fallbacks="<<fallback<<std::endl;
  Ship::Context::DestroyInstance();return 0;
 }catch(const std::exception&e){std::cerr<<"TEXTURE_REFERENCES_ERROR "<<e.what()<<std::endl;Ship::Context::DestroyInstance();return 1;}
}
