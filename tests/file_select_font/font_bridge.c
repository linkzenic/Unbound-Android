#include "soh/Enhancements/Graphics/FileSelectFont.h"
#include <assert.h>
#include <stdio.h>
static bool originalHd, latinHd;
static uint8_t exists(const char* path) {
    if (strstr(path,"/kanji/")) return originalHd;
    return latinHd;
}
int main(void) {
    const char* latin[140];char paths[140][32];
    for(int i=0;i<140;++i){snprintf(paths[i],sizeof paths[i],"__OTR__latin/%d",i+32);latin[i]=paths[i];}
    for(int cp=0;cp<65536;++cp) {
        char original[96];snprintf(original,sizeof original,"__OTR__textures/kanji/gMsgKanji%04XTex",cp);
        int expected= cp>=0x824F&&cp<=0x8258 ? '0'+cp-0x824F :
                      cp>=0x8260&&cp<=0x8279 ? 'A'+cp-0x8260 :
                      cp>=0x8281&&cp<=0x829A ? 'a'+cp-0x8281 :
                      cp==0x8140 ? ' ' : cp==0x8144 ? '.' : cp==0x817C ? '-' : -1;
        assert(FileSelectFont_LatinCodepoint(cp)==expected);
        originalHd=false;latinHd=true;
        assert(FileSelectFont_Resolve(original,true,exists,latin)==(expected<0?(const void*)original:latin[expected-32]));
        assert(FileSelectFont_Resolve(original,false,exists,latin)==original);
        latinHd=false;assert(FileSelectFont_Resolve(original,true,exists,latin)==original);
        originalHd=true;latinHd=true;assert(FileSelectFont_Resolve(original,true,exists,latin)==original);
    }
    const char* malformed[]={"__OTR__textures/nes_font_static/A","__OTR__textures/kanji/gMsgKanji","__OTR__textures/kanji/gMsgKanji82","__OTR__textures/kanji/gMsgKanjiZ260Tex",""};
    for(int i=0;i<5;++i)assert(FileSelectFont_Resolve(malformed[i],true,exists,latin)==malformed[i]);
    assert(FileSelectFont_Resolve(NULL,true,exists,latin)==NULL);
    puts("PASS: all Shift-JIS codepoints, 65 Latin glyphs, Japanese preservation, dedicated HD precedence, missing packs, HD toggle, malformed paths");
}
