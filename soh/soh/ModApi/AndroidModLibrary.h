#pragma once

#ifdef __ANDROID__
#include <vector>

void* ModLoader_LoadAndroidLibrary(const std::vector<char>& image);
#endif
