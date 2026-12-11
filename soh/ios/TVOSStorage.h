#pragma once
#ifdef __cplusplus
extern "C" {
#endif
void TVOSStorage_Prepare(const char* root);
void TVOSStorage_Changed(const char* path);
void TVOSStorage_Deleted(const char* path);
int TVOSStorage_IsDeleted(const char* path);
const char* TVOSStorage_Status(void);
#ifdef __cplusplus
}
#endif
