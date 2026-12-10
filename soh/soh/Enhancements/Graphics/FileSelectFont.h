#pragma once

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

// NTSC ordered fonts use Shift-JIS asset names even for Latin file names.
// Reuse installed Latin HD glyphs only when a dedicated NTSC replacement is absent.
static inline int FileSelectFont_LatinCodepoint(uint16_t codepoint) {
    if (codepoint >= 0x824F && codepoint <= 0x8258) return '0' + codepoint - 0x824F;
    if (codepoint >= 0x8260 && codepoint <= 0x8279) return 'A' + codepoint - 0x8260;
    if (codepoint >= 0x8281 && codepoint <= 0x829A) return 'a' + codepoint - 0x8281;
    switch (codepoint) {
        case 0x8140: return ' ';
        case 0x8144: return '.';
        case 0x817C: return '-';
        default: return -1;
    }
}

static inline const void* FileSelectFont_Resolve(const void* texture, bool altAssets,
                                               uint8_t (*altExists)(const char*), const char* const* latinFont) {
    static const char prefix[] = "__OTR__textures/kanji/gMsgKanji";
    const char* path = (const char*)texture;
    if (!altAssets || path == NULL || strncmp(path, prefix, sizeof(prefix) - 1) != 0) return texture;
    uint16_t codepoint = 0;
    for (int i = 0; i < 4; ++i) {
        char ch = path[sizeof(prefix) - 1 + i];
        int digit = ch >= '0' && ch <= '9' ? ch - '0' :
                    ch >= 'A' && ch <= 'F' ? ch - 'A' + 10 :
                    ch >= 'a' && ch <= 'f' ? ch - 'a' + 10 : -1;
        if (digit < 0) return texture;
        codepoint = (uint16_t)((codepoint << 4) | digit);
    }
    int ascii = FileSelectFont_LatinCodepoint(codepoint);
    if (ascii < 0 || altExists(path)) return texture;
    const char* replacement = latinFont[ascii - 0x20];
    return replacement != NULL && altExists(replacement) ? replacement : texture;
}
