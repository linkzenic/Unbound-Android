#pragma once
#include "global.h"
#include "soh/ResourceManagerHelpers.h"
#include "soh/ModApi/ModQuests/ModQuests.h"
#include <string.h>
#ifdef __cplusplus
extern "C" {
#endif
extern PlayState* gPlayState;
#ifdef __cplusplus
}
#endif
// Archives for several games can be mounted together. Only the loaded NMQ save opts into its native rules.
static inline uint8_t NMQ_IsActive(void) {
    const char* quest = ModQuests_GetActive();
    return gPlayState != NULL && quest != NULL && strcmp(quest, "new-master-quest") == 0 &&
           ResourceMgr_FileExists("romhacks/new-master-quest/v3");
}
static inline uint8_t NMQDeku_IsActive(void) {
    return NMQ_IsActive();
}
