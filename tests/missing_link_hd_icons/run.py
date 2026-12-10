"""Exercise the real ML icon callbacks under ASan/UBSan without a running game."""
from pathlib import Path
import argparse,re,subprocess,tempfile,json,zipfile
p=argparse.ArgumentParser();p.add_argument('--mod-source',type=Path,required=True);p.add_argument('--pack',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--binary',type=Path);p.add_argument('--llvm-nm',type=Path);a=p.parse_args();source=a.mod_source.read_text()
if a.binary:
 assert a.llvm_nm, '--llvm-nm is required with --binary'
 symbols=subprocess.check_output([str(a.llvm_nm),'-an',str(a.binary)],text=True)
 for name in ['sMlHourglassHDIcon','sMlSoulSwordHDIcon']:
  match=re.search(r'^([0-9a-fA-F]+)\s+\w\s+'+name+r'$',symbols,re.M);assert match,name
  assert int(match.group(1),16)%2==0, f'{name} has a segmented-pointer tag in the Android binary'
 print('ML_HD_ICONS: actual Android ELF icon resource paths are even-aligned')
def function(name):
 match=re.search(r'static [^\n]+\b'+name+r'\([^\n]*\)\s*\{',source);assert match,name
 start=match.start();pos=source.index('{',match.start());depth=1;end=pos+1
 while depth:
  if source[end]=='{':depth+=1
  elif source[end]=='}':depth-=1
  end+=1
 return source[start:end]
globals_=source[source.index('static const SOHModApi* sMlHudApi;'):source.index('static const char* MlHud_HDItemIcon')]
with zipfile.ZipFile(a.pack) as z:
 for key in ['hourglass','soul-charged-sword']:assert 'alt/missinglink/graphics/icons/'+key in z.namelist()
 assert not any(n.startswith('alt/textures/icon_item_static/') for n in z.namelist())
fixture=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#define ALIGN_ASSET(x) __attribute__((aligned(x)))
typedef struct PlayState { int unused; } PlayState;
typedef struct SOHModApi { const char*(*GetQuest)(void); uint8_t(*HasResource)(const char*); } SOHModApi;
#define SOH_MOD_API_HAS(api,field) ((api)!=NULL&&(api)->field!=NULL)
#define ITEM_BOOMERANG 14
#define ITEM_BULLET_BAG_40 73
#define ITEM_SWORD_KOKIRI 59
#define ITEM_SLINGSHOT 6
#define AMMO(item) ammo
static int ammo=30,alt=1,present=1;
static const char* quest="missinglink";
static const char* getQuest(void){return quest;}
static uint8_t hasResource(const char* path){assert(strncmp(path,"__OTR__alt/missinglink/graphics/icons/",35)==0);return present;}
static int CVarGetInteger(const char* key,int fallback){assert(strcmp(key,"gSettings.AltAssets")==0);return alt;}
static const char* gItemIcons[100];
'''
fixture+=globals_+'\n'+'\n'.join(function(n) for n in ['MlHud_HDItemIcon','MlHud_OnMessageResolveItemIcon','MlHud_OnKaleidoResolveItemIcon','MlHud_OnInterfaceResolveButtonIcon'])
fixture+=r'''
// Odd addresses are interpreted as segmented pointers by the real renderer.
// A runtime address check alone can pass accidentally on the host linker.
_Static_assert(__alignof__(sMlHourglassHDIcon) >= 2, "Hourglass resource path must be aligned");
_Static_assert(__alignof__(sMlSoulSwordHDIcon) >= 2, "Sword resource path must be aligned");
int main(void){
 assert(((uintptr_t)sMlHourglassHDIcon & 1) == 0);
 assert(((uintptr_t)sMlSoulSwordHDIcon & 1) == 0);
 SOHModApi api={getQuest,hasResource};const char* icon;const char* original="original";gItemIcons[ITEM_BULLET_BAG_40]="ml-low-resolution-sword";
 assert(MlHud_HDItemIcon(ITEM_BOOMERANG)==NULL);sMlHudApi=&api;
 assert(MlHud_HDItemIcon(ITEM_BOOMERANG)==sMlHourglassHDIcon);
 assert(MlHud_HDItemIcon(ITEM_BULLET_BAG_40)==sMlSoulSwordHDIcon);
 assert(MlHud_HDItemIcon(999)==NULL);
 for(int state=0;state<4;state++){
  alt=state!=0;present=state!=1;quest=state==2?NULL:state==3?"another-game":"missinglink";
  assert(MlHud_HDItemIcon(ITEM_BOOMERANG)==NULL);
  icon=original;MlHud_OnMessageResolveItemIcon(ITEM_BOOMERANG,&icon);assert(icon==original);
  icon=original;MlHud_OnKaleidoResolveItemIcon(NULL,ITEM_BOOMERANG,&icon);assert(icon==original);
 }
 alt=1;present=1;quest="missinglink";
 icon=original;MlHud_OnMessageResolveItemIcon(ITEM_BOOMERANG,&icon);assert(icon==sMlHourglassHDIcon);
 icon=original;MlHud_OnKaleidoResolveItemIcon(NULL,ITEM_BOOMERANG,&icon);assert(icon==sMlHourglassHDIcon);
 icon=original;MlHud_OnInterfaceResolveButtonIcon(NULL,1,ITEM_BOOMERANG,&icon);assert(icon==sMlHourglassHDIcon);
 icon=original;MlHud_OnMessageResolveItemIcon(ITEM_BULLET_BAG_40,&icon);assert(icon==sMlSoulSwordHDIcon);
 icon=original;MlHud_OnInterfaceResolveButtonIcon(NULL,0,ITEM_SWORD_KOKIRI,&icon);assert(icon==original);
 ammo=40;icon=original;MlHud_OnInterfaceResolveButtonIcon(NULL,0,ITEM_SWORD_KOKIRI,&icon);assert(icon==sMlSoulSwordHDIcon);
 icon=original;MlHud_OnInterfaceResolveButtonIcon(NULL,1,ITEM_SWORD_KOKIRI,&icon);assert(icon==original);
 present=0;icon=original;MlHud_OnInterfaceResolveButtonIcon(NULL,0,ITEM_SWORD_KOKIRI,&icon);assert(icon==gItemIcons[ITEM_BULLET_BAG_40]);
 present=1;alt=0;icon=original;MlHud_OnInterfaceResolveButtonIcon(NULL,0,ITEM_SWORD_KOKIRI,&icon);assert(icon==gItemIcons[ITEM_BULLET_BAG_40]);
 alt=1;api.GetQuest=NULL;assert(MlHud_HDItemIcon(ITEM_BOOMERANG)==NULL);
 puts("ML_HD_ICONS: real callbacks passed scope, missing-pack, alternate-assets toggle, HUD/pause/message and charged-sword fallback checks under ASan/UBSan");
}
'''
a.scratch.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(prefix='ml-icons-',dir=a.scratch) as directory:
 t=Path(directory);(t/'test.c').write_text(fixture);subprocess.run(['clang','-std=c11','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(t/'test.c'),'-o',str(t/'test')],check=True);subprocess.run([str(t/'test')],check=True)
