#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>
#include <filesystem>
#include <functional>

struct StoreHttpResult {
    std::vector<char> body;
    std::string error;
};

bool ModStore_HasHttps();
// Blocking: call it off the game thread.
StoreHttpResult ModStore_HttpsGet(const std::string& url, size_t maxBytes);
using StoreHttpProgress = std::function<bool(uint64_t received, uint64_t total)>;
// Stream packages to an owned staging file on Android; empty error means success.
std::string ModStore_HttpsDownload(const std::string& url, size_t maxBytes,
                                  const std::filesystem::path& destination, const StoreHttpProgress& progress = {});
void ModStore_HttpsCancel();
