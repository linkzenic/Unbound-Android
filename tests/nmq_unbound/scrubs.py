"""Exercise production scrub-puzzle handlers for vanilla and NMQ scene archives."""
import argparse
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument('--scratch', type=Path, required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
text = (root / 'soh/src/overlays/actors/ovl_En_Hintnuts/z_en_hintnuts.c').read_text()


def function(name):
    import re
    match = re.search(r'(?:static )?(?:void|s16) ' + name + r'\([^;]*?\) \{', text)
    if not match:
        raise ValueError(f'Function not found: {name}')
    depth, end = 1, match.end()
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[match.start():end]


profile = (root / 'soh/soh/Enhancements/romhacks/NativeHackProfile.h').read_text()
profile = profile[profile.index('static inline uint8_t NMQ_IsActive'):]
functions = profile + '\n' + '\n'.join(function(n) for n in [
    'EnHintnuts_GetPuzzleLength', 'EnHintnuts_HitByScrubProjectile1',
    'EnHintnuts_HitByScrubProjectile2', 'EnHintnuts_SetupFreeze'])
harness = r'''
#include <assert.h>
#include <stdint.h>
#include <string.h>
typedef int16_t s16;
enum { ACTORCAT_ENEMY=1, ACTORCAT_BG=2, ACTOR_FLAG_ATTENTION_ENABLED=1,
       ACTOR_FLAG_HOSTILE=2, ACTOR_FLAG_FRIENDLY=4, ACTOR_FLAG_UPDATE_CULLING_DISABLED=8,
       AC_ON=1, NA_SE_EN_NUTS_DAMAGE=1, NA_SE_EN_NUTS_FAINT=2, NA_SE_SY_ERROR=3 };
typedef struct { int params, textId, category, flags, colorFilterTimer; } Actor;
enum { SCENE_DEKU_TREE=0, SCENE_DEKU_TREE_BOSS=17 };
typedef struct { int actorCtx, sceneNum; } PlayState;
static PlayState currentScene={0};
static PlayState* gPlayState=&currentScene;
typedef struct EnHintnuts EnHintnuts;
struct EnHintnuts { Actor actor; int skelAnime, animFlagAndTimer;
    struct { struct { int height; } dim; struct { int acFlags; } base; } collider;
    void (*actionFunc)(EnHintnuts*, PlayState*); };
static s16 sPuzzleCounter, sPuzzleLength;
static int fullProfile, hasProfile, errors, gHintNutsUnburrowAnim, gHintNutsFreezeAnim;
static int ResourceMgr_FileExists(const char* path) {
    if (strcmp(path,"romhacks/new-master-quest/v3")==0) return fullProfile || hasProfile;
    return 0;
}
static const char* activeQuest="new-master-quest";
static const char* ModQuests_GetActive(void){return activeQuest;}
static void Actor_ChangeCategory(PlayState* p,int* c,Actor* a,int category) { a->category=category; }
static void Animation_MorphToPlayOnce(int* s,int* a,float f) {}
static void Animation_PlayLoop(int* s,int* a) {}
static void Audio_PlayActorSound2(Actor* a,int s) {}
static void Actor_SetColorFilter(Actor* a,int b,int c,int d,int e) {}
static void Sfx_PlaySfxCentered(int s) { errors++; }
static void EnHintnuts_BeginFreeze(EnHintnuts* a,PlayState* p) {}
static void EnHintnuts_BeginRun(EnHintnuts* a,PlayState* p) {}
static void EnHintnuts_Freeze(EnHintnuts* a,PlayState* p) {}
@FUNCTIONS@
static void testOrder(const int* order,int n) {
    PlayState play={0}; EnHintnuts actors[5]={0}; int correct=1;
    sPuzzleCounter=0;errors=0;
    for(int i=0;i<n;i++) {
        actors[i].actor.params=i+1;
        actors[i].actor.textId=i==n-1 ? 0x109B : 0;
        actors[i].actor.category=ACTORCAT_ENEMY;
    }
    for(int i=0;i<n;i++) {
        int id=order[i];correct &= id==i+1;
        EnHintnuts* a=&actors[id-1];
        EnHintnuts_HitByScrubProjectile1(a,&play);
        EnHintnuts_HitByScrubProjectile2(a);
        if(a->actionFunc==EnHintnuts_BeginFreeze) EnHintnuts_SetupFreeze(a);
    }
    if(correct) {
        assert(sPuzzleCounter==n-1);
        assert(actors[n-1].actor.category==ACTORCAT_BG);
        assert(actors[n-1].actionFunc==EnHintnuts_BeginRun);
        assert(errors==0);
    } else {
        assert(sPuzzleCounter==-(n+1));
        assert(actors[n-1].actor.category==ACTORCAT_ENEMY);
        assert(errors==1);
        EnHintnuts_HitByScrubProjectile2(&actors[0]);
        assert(sPuzzleCounter==1); // A fresh valid attempt after the reset.
    }
}
static void permutations(int* a,int begin,int n) {
    if(begin==n) {testOrder(a,n);return;}
    for(int i=begin;i<n;i++) {
        int t=a[i];a[i]=a[begin];a[begin]=t;
        permutations(a,begin+1,n);
        t=a[i];a[i]=a[begin];a[begin]=t;
    }
}
int main(void) {
    fullProfile=1; currentScene.sceneNum=7; assert(NMQ_IsActive() && NMQDeku_IsActive());
    fullProfile=0; assert(!NMQ_IsActive() && !NMQDeku_IsActive());
    hasProfile=1;
    currentScene.sceneNum=2;assert(NMQDeku_IsActive());
    activeQuest="missinglink";assert(!NMQDeku_IsActive());activeQuest="";assert(!NMQ_IsActive());activeQuest="new-master-quest";
    currentScene.sceneNum=17;assert(NMQDeku_IsActive());
    gPlayState=NULL;assert(!NMQDeku_IsActive());gPlayState=&currentScene;
    currentScene.sceneNum=0;assert(NMQDeku_IsActive());
    for(hasProfile=0;hasProfile<2;hasProfile++) {
        sPuzzleLength=EnHintnuts_GetPuzzleLength();
        assert(sPuzzleLength==(hasProfile?5:3));
        int order[5]={1,2,3,4,5};permutations(order,0,sPuzzleLength);
        EnHintnuts flower={0};flower.actor.params=10;flower.actor.category=ACTORCAT_ENEMY;
        sPuzzleCounter=0;EnHintnuts_HitByScrubProjectile2(&flower);
        assert(sPuzzleCounter==0);
    }
    return 0;
}
'''.replace('@FUNCTIONS@', functions)
args.scratch.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=args.scratch, prefix='scrub-test-') as tmp:
    source, binary = Path(tmp) / 'test.c', Path(tmp) / 'test'
    source.write_text(harness)
    subprocess.run(['cc', '-std=c17', '-fsanitize=address,undefined', str(source), '-o', str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
print('Passed: all 6 vanilla and 120 NMQ scrub orders, reset/retry, profile selection, and flower exclusion.')
