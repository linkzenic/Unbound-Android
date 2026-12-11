"""Check the production HUD icon resolver with custom and virtual HUD items."""
import argparse
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--scratch', type=Path, required=True)
a = p.parse_args()
source = (root / 'soh/src/code/z_parameter.c').read_text()
start = source.index('const char* Interface_ResolveButtonIconPath(')
end = source.index('\nvoid Interface_DrawItemIconTexture', start)
fixture = r'''
#include <cassert>
#include <cstring>
using u8 = unsigned char;
using u16 = unsigned short;
struct PlayState {};
constexpr u16 ITEM_CUSTOM = 240, ITEM_NONE = 255;
struct { struct { u16 buttonItems[8]; } equips; } gSaveContext{};
const char* gItemIcons[240]{};
struct SOHCustomItemDefinition { const char* key; } sword{"sword"}, hourglass{"hourglass"};
enum SOHItemIconSurface { SOH_ITEM_ICON_B_BUTTON, SOH_ITEM_ICON_C_BUTTON, SOH_ITEM_ICON_DPAD };
bool virtualOcarina = false;
u16 lastHookItem = ITEM_NONE;
u16 ControllerHud_EffectiveItem(u8 button, u16 original, bool) {
    return virtualOcarina && button == 4 ? 7 : original;
}
const char* CustomItemRegistry_GetEquippedKey(u8 button) { return button == 0 ? "sword" : "hourglass"; }
const SOHCustomItemDefinition* CustomItemRegistry_Find(const char* key) { return !strcmp(key,"sword") ? &sword : &hourglass; }
const char* CustomItemRegistry_ResolveTexture(const char* key, SOHItemIconSurface surface) {
    if (!strcmp(key,"sword")) { assert(surface == SOH_ITEM_ICON_B_BUTTON); return "custom-sword"; }
    assert(surface == SOH_ITEM_ICON_DPAD); return "custom-hourglass";
}
void GameInteractor_ExecuteOnInterfaceResolveButtonIcon(PlayState*, u8, u16 item, const char**) { lastHookItem = item; }
@RESOLVER@
int main() {
    PlayState play;
    gSaveContext.equips.buttonItems[0] = ITEM_CUSTOM;
    gSaveContext.equips.buttonItems[4] = ITEM_CUSTOM;
    assert(!strcmp(Interface_ResolveButtonIconPath(&play,0),"custom-sword"));
    assert(lastHookItem == ITEM_CUSTOM);
    assert(!strcmp(Interface_ResolveButtonIconPath(&play,4),"custom-hourglass"));
    virtualOcarina = true; gItemIcons[7] = "ocarina";
    assert(!strcmp(Interface_ResolveButtonIconPath(&play,4),"ocarina"));
    assert(lastHookItem == 7);
    assert(!strcmp(Interface_ResolveButtonIconPath(&play,0),"custom-sword"));
    gSaveContext.equips.buttonItems[0] = 2; gItemIcons[2] = "standard-item";
    assert(!strcmp(Interface_ResolveButtonIconPath(&play,0),"standard-item"));
    assert(Interface_ResolveButtonIconPath(&play,8) == nullptr);
}
'''.replace('@RESOLVER@', source[start:end])
a.scratch.mkdir(parents=True, exist_ok=True)
cpp = a.scratch / 'custom_items.cpp'
cpp.write_text(fixture)
exe = a.scratch / 'custom_items'
subprocess.run(['c++', '-std=c++20', '-fsanitize=address,undefined', str(cpp), '-o', str(exe)], check=True)
subprocess.run([str(exe)], check=True)
print('PASS: custom sword/hourglass icons, virtual ocarina, standard icons and icon hooks')
