"""Test actual autosave gates/timers and quest manifest policy without a ROM."""
from pathlib import Path
import argparse,re,subprocess,tempfile,json,shlex
p=argparse.ArgumentParser();p.add_argument('--scratch',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2]
def function(path,name):
 s=path.read_text();m=re.search(r'^(?:extern "C" )?(?:static )?[\w:<>, ]+\b'+name+r'\([^;]*?\) \{',s,re.M);assert m,name;start=m.start();b=s.index('{',m.start());depth=1;i=b+1
 while depth:
  if s[i]=='{':depth+=1
  if s[i]=='}':depth-=1
  i+=1
 return s[start:i]
autosave=root/'soh/soh/Enhancements/QoL/Autosave.cpp'
functions='\n'.join(function(autosave,n) for n in ['Autosave_CanSave','Autosave_PerformSave','Autosave_IntervalSave','Autosave_SoftResetSave'])
quest_function=function(root/'soh/soh/ModApi/ModQuests/ModQuests.cpp','ModQuests_UsesOcarinaSongAutosaveGuard')
parser=function(root/'soh/soh/ModApi/ModLoader.cpp','ReadQuestDeclaration')
fixture=r'''
#include "soh/ModApi/ModQuests/ModQuests.h"
#include <nlohmann/json.hpp>
#include <optional>
#include <cassert>
#include <cstdio>
#include <cstdint>
using Json=nlohmann::json;
#define SPDLOG_ERROR(...) ((void)0)
static std::vector<std::string> ReadStringArray(const Json& j,const char* key){return j.value(key,std::vector<std::string>{});}
@PARSER@
struct ModQuest{ModQuestDeclaration declaration;};static ModQuest quest;static const ModQuest* currentQuest=nullptr;static char sActive[32]="";
static const ModQuest* FindQuest(const char*){return currentQuest;}
@QUEST@
struct PlayState{unsigned gameplayFrames=100;int sceneNum=85;};static PlayState play;static PlayState* gPlayState=&play;
struct SaveContext{int fileNum=0;};static SaveContext gSaveContext;
static bool saveLoaded=true,exists=true,paused=false,hasSong=false;static int ocarina=8;
struct GameInteractor{static bool IsSaveLoaded(bool){return saveLoaded;}static bool IsGameplayPaused(){return paused;}};
struct SaveManager{static SaveManager* Instance;bool SaveFile_Exist(int){return exists;}};static SaveManager manager;SaveManager* SaveManager::Instance=&manager;
#define SCENE_CHAMBER_OF_THE_SAGES 68
#define SCENE_CUTSCENE_MAP 81
#define ITEM_OCARINA_TIME 8
#define QUEST_SONG_TIME 16
#define CHECK_QUEST_ITEM(x) (hasSong)
#define INV_CONTENT(x) (ocarina)
static uint64_t now=0,lastSaveTimestamp=0;static constexpr uint64_t THREE_MINUTES_IN_UNIX=180000;
static uint64_t GetUnixTimestamp(){return now;}static int writes=0,notifications=0;
static void Play_PerformSave(PlayState* p){assert(p==&play);writes++;}
#define CVAR_ENHANCEMENT(x) x
static int CVarGetInteger(const char*,int d){return d;}
struct Notice{std::string message;};struct Notification{static void Emit(Notice){notifications++;}};
@FUNCTIONS@
int main(){
 Json ml=Json::parse(R"MANIFEST(@MANIFEST@)MANIFEST");auto declared=ReadQuestDeclaration(ml,"missinglink");assert(declared&&declared->isRomhack&&!declared->ocarinaSongAutosaveGuard);
 quest.declaration=*declared;currentQuest=&quest;
 assert(Autosave_CanSave()); // Actual ML starting inventory: Ocarina of Time, no Song of Time.
 currentQuest=nullptr;assert(!Autosave_CanSave());hasSong=true;assert(Autosave_CanSave());hasSong=false;ocarina=7;assert(Autosave_CanSave());ocarina=8;
 Json normal=ml;normal["quest"].erase("ocarina_song_autosave_guard");assert(ReadQuestDeclaration(normal,"legacy")->ocarinaSongAutosaveGuard);
 Json mode=ml;mode["quest"]["kind"]="mode";assert(ReadQuestDeclaration(mode,"mode")->ocarinaSongAutosaveGuard);
 currentQuest=&quest;play.gameplayFrames=59;assert(!Autosave_CanSave());play.gameplayFrames=60;assert(Autosave_CanSave());
 play.sceneNum=SCENE_CHAMBER_OF_THE_SAGES;assert(!Autosave_CanSave());play.sceneNum=SCENE_CUTSCENE_MAP;assert(!Autosave_CanSave());play.sceneNum=85;
 exists=false;assert(!Autosave_CanSave());exists=true;saveLoaded=false;assert(!Autosave_CanSave());saveLoaded=true;
 now=179999;Autosave_IntervalSave();assert(writes==0);now=180000;Autosave_IntervalSave();assert(writes==1&&notifications==1&&lastSaveTimestamp==now);
 now=180001;Autosave_IntervalSave();assert(writes==1);now=360000;paused=true;Autosave_IntervalSave();assert(writes==1);paused=false;Autosave_IntervalSave();assert(writes==2&&notifications==2);
 currentQuest=nullptr;now=540000;Autosave_IntervalSave();Autosave_SoftResetSave();assert(writes==2);
 currentQuest=&quest;Autosave_SoftResetSave();assert(writes==3);play.sceneNum=SCENE_CUTSCENE_MAP;Autosave_SoftResetSave();assert(writes==3);
 puts("PASS: real manifest opt-out, conservative defaults, vanilla Ocarina story protection, ML start inventory, deleted/debug/title saves, protected scenes, first-frame delay, 3-minute interval, paused retry, soft-reset and notifications");
}
'''.replace('@PARSER@',parser).replace('@QUEST@',quest_function).replace('@FUNCTIONS@',functions).replace('@MANIFEST@',a.manifest.read_text())
commands=json.loads((root/'Android/app/.cxx/Debug/4673381m/arm64-v8a/compile_commands.json').read_text());args=shlex.split(next(x for x in commands if x['file'].endswith('/mod_menu.cpp'))['command']);json_dir=next(args[i+1] for i,x in enumerate(args[:-1]) if x=='-isystem' and 'nlohmann' in args[i+1])
with tempfile.TemporaryDirectory(prefix='autosave-policy-',dir=a.scratch) as temp:
 d=Path(temp);(d/'check.cpp').write_text(fixture);subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-I'+str(root/'soh'),'-I'+json_dir,str(d/'check.cpp'),'-o',str(d/'check')],check=True);subprocess.run([str(d/'check')],check=True)
