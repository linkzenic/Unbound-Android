"""Run production late-game boss setup/steering code with ASan and UBSan."""
import argparse,re,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--scratch',type=Path,required=True);a=p.parse_args();a.scratch.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[2]
def fn(actor,name):
 s=(root/f'soh/src/overlays/actors/ovl_{actor}/z_{actor.lower()}.c').read_text();m=re.search(r'(?:void|s32) '+name+r'\([^;]*?\)\s*\{',s);end=m.end();depth=1
 while depth:depth+=(s[end]=='{')-(s[end]=='}');end+=1
 return s[m.start():end]
profile=(root/'soh/soh/Enhancements/romhacks/NativeHackProfile.h').read_text();profile=profile[profile.index('static inline uint8_t'):]
s=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
typedef float f32;typedef short s16;typedef unsigned char u8;
enum {SCENE_DEKU_TREE=0,SCENE_DEKU_TREE_BOSS=17,AC_ON=1,GDF_CENTER_POS=0};
typedef struct {int sceneNum;} PlayState;static PlayState state;static PlayState* gPlayState=&state;
static int full,deku;static int ResourceMgr_FileExists(const char*p){return strstr(p,"/v3")?full:deku;}
static const char* activeQuest="new-master-quest";
static const char* ModQuests_GetActive(void){return activeQuest;}
@PROFILE@
typedef struct Actor {struct {float x,y,z;}velocity;struct {struct {s16 y;}rot;}shape,world;s16 yawTowardsPlayer;void* parent;} Actor;
typedef struct BossGanon {Actor actor;int unk_1C2,timers[4],unk_1AA,unk_1AC;float fwork[4];void(*actionFunc)(struct BossGanon*,PlayState*);} BossGanon;
static void BossGanon_ChargeBigMagic(BossGanon*a,PlayState*p){}
static float Rand_ZeroFloat(float f){return f*0.25f;}
typedef struct BossGanon2 {Actor actor;int unk_313,unk_334;float unk_320;} BossGanon2;
static float target,step;static void Math_ApproachS(s16*a,int b,int c,float d){}
static void Math_ApproachF(float*a,float t,float scale,float s){target=t;step=s;}
typedef struct BossSst {int timer,ready;void(*actionFunc)(struct BossSst*,PlayState*);} BossSst;
static void BossSst_HeadNeutral(BossSst*a,PlayState*p){}
typedef struct BossTw {Actor actor;int timers[4];float rotateSpeed;void(*actionFunc)(struct BossTw*,PlayState*);} BossTw;
static void BossTw_TurnToPlayer(BossTw*a,PlayState*p){}static void BossTw_ShootBeam(BossTw*a,PlayState*p){}
@FUNCTIONS@
int main(void){
 for(full=0;full<2;full++)for(int scene=0;scene<110;scene++){
  state.sceneNum=scene;deku=0;assert(NMQ_IsActive()==full);assert(NMQDeku_IsActive()==full);
  BossGanon g={0};BossGanon_SetupChargeBigMagic(&g,&state);assert(g.timers[0]==(full?0:30));assert(g.actionFunc==BossGanon_ChargeBigMagic);
  BossSst b={0};BossSst_HeadSetupNeutral(&b);assert(b.timer==(full?63:127));assert(b.actionFunc==BossSst_HeadNeutral);
  for(int phase=0;phase<2;phase++){
   BossGanon2 g2={0};g2.unk_334=phase;target=-1;step=-1;func_808FFBBC(&g2,&state,1);
   assert(target==((full||phase)?5000:3000));assert(step==((full||phase)?200:30));
  }
  BossTw other={0},tw={0};tw.actor.parent=&other;
  BossTw_SetupTurnToPlayer(&tw,&state);assert(tw.timers[0]==(full?10:60));
  other.actionFunc=BossTw_ShootBeam;BossTw_SetupTurnToPlayer(&tw,&state);assert(tw.timers[0]==(full?10:40));
 }
 full=0;deku=1;state.sceneNum=5;assert(!NMQ_IsActive()&&!NMQDeku_IsActive());
 state.sceneNum=0;assert(!NMQDeku_IsActive());state.sceneNum=17;assert(!NMQDeku_IsActive());
 full=1;activeQuest=NULL;assert(!NMQ_IsActive());activeQuest="missinglink";assert(!NMQ_IsActive());activeQuest="";assert(!NMQ_IsActive());activeQuest="new-master-quest";assert(NMQ_IsActive());
 gPlayState=NULL;assert(!NMQ_IsActive()&&!NMQDeku_IsActive());return 0;
}
'''.replace('@PROFILE@',profile).replace('@FUNCTIONS@','\n'.join(fn(actor,name) for actor,name in [('Boss_Ganon','BossGanon_SetupChargeBigMagic'),('Boss_Ganon2','func_808FFBBC'),('Boss_Sst','BossSst_HeadSetupNeutral'),('Boss_Tw','BossTw_SetupTurnToPlayer')]))
with tempfile.TemporaryDirectory(dir=a.scratch,prefix='full-game-') as d:
 p=Path(d);(p/'test.c').write_text(s);subprocess.run(['cc','-std=c17','-fsanitize=address,undefined',str(p/'test.c'),'-o',str(p/'test')],check=True);subprocess.run([str(p/'test')],check=True)
print('Passed: production Ganondorf, Ganon, Bongo Bongo and Twinrova setup/steering for vanilla and full NMQ in 110 scenes; loaded-quest isolation.')
