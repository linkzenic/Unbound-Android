#ifdef NDEBUG
#undef NDEBUG
#endif
#include <ship/Context.h>
#include <ship/resource/ResourceManager.h>
#include <ship/resource/archive/ArchiveManager.h>
#include "soh/Enhancements/game-interactor/GameInteractor.h"
#include "soh/Enhancements/romhacks/NativeHackProfile.h"
void ModLoader_LoadMods();
#include "soh/OTRGlobals.h"
#include "soh/unbound/SceneDB.h"
#include <nlohmann/json.hpp>
#include <fstream>
#include <cassert>
#include <iostream>
#include <unistd.h>
extern "C" int VerifyCompatibility(const char* path) {
 nlohmann::json c;std::ifstream(path)>>c;
 assert(chdir(c.at("scratch").get<std::string>().c_str())==0);std::filesystem::create_directories("mods");
 Ship::Context::SetAndroidDataRootPath(c.at("scratch"));auto ctx=Ship::Context::CreateUninitializedInstance("Quest Isolation Check","quest-check","config.json");assert(ctx->InitConfiguration()&&ctx->InitConsoleVariables());
 GameInteractor::Instance=new GameInteractor();
 assert(ctx->InitResourceManager(c.at("archives").get<std::vector<std::string>>(),{},64));auto rm=ctx->GetResourceManager();auto am=rm->GetArchiveManager();
 auto mounted=am->GetArchives();
 for(const auto& archive:*mounted){auto files=archive->ListFiles();for(const auto& [hash,name]:*files)ExtensionCache[name]={name,""};}
 assert(ResourceMgr_FileExists("romhacks/new-master-quest/v3"));
 SceneDB::Instance->LoadCustomScenes();
 assert(ModQuests_Count()==0);ModLoader_LoadMods();assert(ModQuests_Count()==1);assert(std::string(ModQuests_GetName(0))=="New Master Quest");
 ModQuestDeclaration ml{"missinglink","The Missing Link","ML",true,{},"objects/object_ml_mag/gMlTitleLogoTex",false,false};assert(ModQuests_Declare(ml,"ml-test",c.at("ml")));
 ModQuests_FinishLoading();
 const std::string scene="scenes/nonmq/ydan_scene/ydan_scene";
 auto selected=[&](){auto a=am->GetArchiveFromFile(scene);assert(a);return a->GetPath();};
 std::cout<<"BASE_SCENE_ROUTE "<<SceneDB::Instance->GetScenePath(SCENE_HYRULE_FIELD,false)<<std::endl;
 assert(SceneDB::Instance->GetScenePath(SCENE_HYRULE_FIELD,false)=="scenes/spot00/scene.json");
 assert(selected()==c.at("base"));assert(std::string(ModQuests_GetName(0))=="New Master Quest");assert(!ModQuests_GetFileLogo("new-master-quest"));assert(ModQuests_GetFileLogo("missinglink"));assert(!ModQuests_GetFileLogo("unknown"));assert(!ModQuests_CanOpenFile("uninstalled-quest"));assert(ModQuests_CanOpenFile(""));
 PlayState play{};
 for(int i=0;i<20;i++) {
  gPlayState=nullptr;ModQuests_ChooseModQuest(0);ModQuests_StartNewFile(true);assert(std::string(ModQuests_GetActive())=="new-master-quest");assert(selected()==c.at("nmq"));assert(SceneDB::Instance->GetScenePath(SCENE_HYRULE_FIELD,false)=="scenes/shared/spot00_scene/spot00_scene");gPlayState=&play;assert(NMQ_IsActive());
  gPlayState=nullptr;ModQuests_LeaveFile();ModQuests_ChooseModQuest(1);ModQuests_StartNewFile(true);assert(std::string(ModQuests_GetActive())=="missinglink");assert(selected()!=c.at("nmq"));assert(SceneDB::Instance->GetScenePath(SCENE_HYRULE_FIELD,false)=="scenes/spot00/scene.json");gPlayState=&play;assert(!NMQ_IsActive());
  gPlayState=nullptr;ModQuests_LeaveFile();ModQuests_ChooseGameQuest();ModQuests_StartNewFile(false);assert(ModQuests_GetActive()==nullptr);assert(selected()==c.at("base"));gPlayState=&play;assert(!NMQ_IsActive());
 }
 gPlayState=nullptr;ModQuests_SetTitleChoice("new-master-quest");ModQuests_ShowTitleWorld();assert(selected()==c.at("nmq"));assert(ModQuests_GetActive()==nullptr);
 ModQuests_SetTitleChoice("oot");ModQuests_ShowTitleWorld();assert(selected()==c.at("base"));
 std::cout<<"NMQ_UNBOUND_WORLDS passed: actual data-only quest discovery, NMQ/ML/OoT identities, 20 resource-priority round trips, native rule isolation with all markers mounted, missing-game handling, logo lookup, title choices; no player save files touched"<<std::endl;
 // This harness loads the application DSO outside SDL/Activity lifecycle. Keep its process-owned services alive.
 _Exit(0);
 return 0;
}
