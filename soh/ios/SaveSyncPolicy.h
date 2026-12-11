#pragma once
#include <string>
#include <string_view>

namespace SaveSync {
enum class Action { None, Upload, Download, Conflict };

// Empty digests mean missing files. Deletions never propagate automatically.
// A baseline is the last content verified on both sides, not a timestamp.
inline Action Plan(std::string_view local, std::string_view remote,
                   std::string_view baseline) {
    if (local == remote) return Action::None;
    if (local.empty()) return remote.empty() ? Action::None : Action::Download;
    if (remote.empty()) return Action::Upload;
    if (baseline.empty()) return Action::Conflict;
    if (local == baseline) return Action::Download;
    if (remote == baseline) return Action::Upload;
    return Action::Conflict;
}

inline bool IsSaveName(std::string_view name) {
    if (name == "global.sav") return true;
    if (!name.starts_with("file") || !name.ends_with(".sav")) return false;
    auto digits = name.substr(4, name.size() - 8);
    if (digits.empty() || digits.front() == '0' || digits.size() > 9) return false;
    for (char c : digits) if (c < '0' || c > '9') return false;
    return true;
}

// A download remains staged if play or another sync changed the local save
// after its manifest was read. Never replace the new local content blindly.
inline bool CanApply(std::string_view expectedLocal, std::string_view currentLocal,
                     bool gameRunning) {
    return !gameRunning && expectedLocal == currentLocal;
}
}
