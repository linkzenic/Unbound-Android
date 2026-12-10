#pragma once
#include <string>
#ifdef __ANDROID__
// The returned path is an app-cache staging file, owned by the caller.
std::string Android_PickModFile(const std::string& title);
#endif
