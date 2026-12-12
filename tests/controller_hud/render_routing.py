"""Count actual native HUD draw commands, including an opaque replacement-texture case."""
import argparse
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--scratch', type=Path, required=True)
a = p.parse_args()
s = (root / 'soh/src/code/z_parameter.c').read_text()
def block(start):
    begin = s.index(start)
    opening = s.index('{', begin)
    depth, end = 1, opening + 1
    while depth:
        depth += (s[end] == '{') - (s[end] == '}')
        end += 1
    return s[begin:end]
plates = block('    if (!ControllerHud_IsActive()) {\n        // B Button Color & Texture')
navi = block('            if (!ControllerHud_DrawNavi(play, temp, cUpLabelTextures[gSaveContext.language])) {')
fixture = r'''
#include <cassert>
#include <cstdio>
using s16 = short;
static bool themed;
static int draws;
static int buffer[32], *OVERLAY_DISP = buffer;
// Deliberately ignore alpha: opaque HD replacements must receive no old geometry.
#define gDPPipeSync(...) ((void)0)
#define gDPSetCombineMode(...) ((void)0)
#define gDPSetPrimColor(...) ((void)0)
#define gDPSetEnvColor(...) ((void)0)
#define gDPSetCombineLERP(...) ((void)0)
#define gDPLoadTextureBlock_4b(...) ((void)0)
#define gSPWideTextureRectangle(...) (++draws)
#define Gfx_TextureIA8(...) (++draws, OVERLAY_DISP)
#define MAX(a,b) ((a)>(b)?(a):(b))
#define CLAMP(a,b,c) (a)
bool ControllerHud_IsActive() { return themed; }
int ControllerHud_DrawNavi(void*, int, void*) { return themed; }
int TouchHud_ItemRect(int, short*, short*, short*) { return 0; }
void TouchHud_MarkContent(int) {}
float CVarGetFloat(const char*, float value) { return value; }
#define CVAR_SETTING(x) x
struct { int language = 0; } gSaveContext;
void* cUpLabelTextures[3]{};
short C_Up_BTN_Pos[2]{}, LabelX_Navi = 0, LabelY_Navi = 0;
void NativePlates() { @PLATES@ }
void NativeNavi() { void* play = nullptr; int temp = 255; @NAVI@ }
int main() {
    themed = false; draws = 0; NativePlates(); assert(draws == 4);
    themed = true; draws = 0; NativePlates(); assert(draws == 0);
    themed = false; draws = 0; NativeNavi(); assert(draws == 2);
    themed = true; draws = 0; NativeNavi(); assert(draws == 0);
    puts("PASS: native HUD plates/Navi draw normally, but submit no duplicate geometry under a controller theme");
}
'''.replace('@PLATES@', plates).replace('@NAVI@', navi)
a.scratch.mkdir(parents=True, exist_ok=True)
cpp = a.scratch / 'render_routing.cpp'
cpp.write_text(fixture)
exe = a.scratch / 'render_routing'
subprocess.run(['c++', '-std=c++20', str(cpp), '-o', str(exe)], check=True)
subprocess.run([str(exe)], check=True)

# ML submits independent drop-shadow geometry before Interface_Draw. Exercise it too.
ml = (root / 'soh/builtin/missinglink/ml_hud.c').read_text()
begin = ml.index('static void MlHud_DrawButtonShadows(')
end = ml.index('// ML\'s 1 px black shadow', begin)
shadow = ml[begin:end]
fixture = r"""
#include <cassert>
#include <cstdio>
using s32 = int; using s16 = short; using u16 = unsigned short;
struct InterfaceContext {u16 bAlpha=255,cLeftAlpha=255,cDownAlpha=255,cRightAlpha=255,startAlpha=255;};
struct PauseContext {int state=0;};
struct PlayState {InterfaceContext interfaceCtx; PauseContext pauseCtx; struct {void* gfxCtx;} state;};
struct MlHudStart {short x,y,width,height,widthFactor,heightFactor;};
static bool themed, touch; static int draws;
static int buffer[32], *OVERLAY_DISP=buffer;
bool ControllerHud_IsActive(){return themed;}
bool TouchHud_IsActive(){return touch;}
#define OPEN_DISPS(...) ((void)0)
#define CLOSE_DISPS(...) ((void)0)
#define gDPPipeSync(...) ((void)0)
#define gDPSetCombineMode(...) ((void)0)
#define gDPSetEnvColor(...) ((void)0)
#define gDPSetPrimColor(...) ((void)0)
#define gSPWideTextureRectangle(...) (++draws)
#define Gfx_TextureIA8(...) (++draws, OVERLAY_DISP)
#define MIN(a,b) ((a)<(b)?(a):(b))
#define ORIGINAL_LOCATION 0
#define C_LEFT_BUTTON_X 1
#define C_LEFT_BUTTON_Y 1
#define C_DOWN_BUTTON_X 1
#define C_DOWN_BUTTON_Y 1
#define C_RIGHT_BUTTON_X 1
#define C_RIGHT_BUTTON_Y 1
#define R_ITEM_BTN_X(...) 0
#define R_ITEM_BTN_Y(...) 0
int MlHud_CVar(const char*,const char*,int v){return v;}
float MlHud_CVarFloat(const char*,const char*,float v){return v;}
void MlHud_Place(const char*,bool,int,int,short*,short*){}
void MlHud_PlaceStart(MlHudStart*){}
@SHADOW@
int main(){
 PlayState play;
 for(int pause : {0,6,7}){
  play.pauseCtx.state=pause;
  for(bool theme : {false,true})for(bool overlay : {false,true}){
   themed=theme;touch=overlay;draws=0;MlHud_DrawButtonShadows(&play);
   assert(draws==((theme||overlay)?0:4)+(pause?1:0));
  }
 }
 puts("PASS: ML original B/C shadows suppressed for controller/touch HUD; original HUD and pause Start retained");
}
""".replace('@SHADOW@', shadow).replace('#include <cassert>', '#include <cassert>\n#include <initializer_list>')
cpp = a.scratch / 'ml_shadows.cpp'
cpp.write_text(fixture)
exe = a.scratch / 'ml_shadows'
subprocess.run(['c++', '-std=c++20', str(cpp), '-o', str(exe)], check=True)
subprocess.run([str(exe)], check=True)
