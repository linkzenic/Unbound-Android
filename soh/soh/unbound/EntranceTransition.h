#pragma once
#include "z64.h"

// Opening file select uses a negative transition marker rather than an
// entrance. Check the entrance and scene layer before reading the dynamic table.
static inline bool Entrance_TransitionContinuesBgm(const EntranceInfo* entries, s32 count, s32 entrance, s32 layer) {
    if (entries == NULL || entrance < 0 || layer < 0 || entrance >= count || layer >= count - entrance) {
        return false;
    }
    return (entries[entrance + layer].field & ENTRANCE_INFO_CONTINUE_BGM_FLAG) != 0;
}
