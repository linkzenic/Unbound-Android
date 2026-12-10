#pragma once
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <string>
#include <vector>

namespace SharedGraphicsFolder {
// Discover data packs without copying, renaming, or applying pending operations
// in another application's folder. Unbound's own mods folder remains its write target.
inline std::vector<std::filesystem::path> ListFiles(const std::string& folder, const std::string& ownFolder) {
    namespace fs = std::filesystem;
    std::vector<fs::path> files;
    if (folder.empty()) {
        return files;
    }
    std::error_code error;
    const fs::path root = fs::weakly_canonical(folder, error);
    if (error || !fs::is_directory(root, error) || error) {
        return files;
    }
    const fs::path own = fs::weakly_canonical(ownFolder, error);
    if (!error && root == own) {
        return files;
    }
    error.clear();
    fs::recursive_directory_iterator entry(root, fs::directory_options::skip_permission_denied, error), end;
    while (!error && entry != end) {
        std::error_code typeError;
        if (entry->is_regular_file(typeError) && !typeError) {
            std::string extension = entry->path().extension().string();
            std::transform(extension.begin(), extension.end(), extension.begin(),
                           [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
            if (extension == ".otr" || extension == ".o2r") {
                files.push_back(entry->path());
            }
        }
        entry.increment(error);
    }
    std::sort(files.begin(), files.end());
    return files;
}

inline bool IsCodeResource(const std::string& path) {
    return path.starts_with("bin/");
}
} // namespace SharedGraphicsFolder
