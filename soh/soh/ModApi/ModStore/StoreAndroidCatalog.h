#pragma once
#include "StoreCatalog.h"
#include <set>

// Merge by mod ID so existing packs and installed files use one entry for each mod.
// Android builds remain selected even if the desktop-only upstream version moves ahead.
inline bool ModStore_MergeAndroidCatalog(StoreCatalog& upstream, const StoreCatalog& android) {
    constexpr const char* origin = "https://github.com/linkzenic/Unbound-Android-Mods/releases/download/";
    for (const auto& [id, mod] : android.mods) {
        if (mod.build.url.rfind(origin, 0) != 0 || mod.build.file != id + ".o2r") return false;
    }
    for (const auto& [id, mod] : android.mods) {
        auto selected = mod;
        selected.androidBuild = true;
        upstream.mods.insert_or_assign(id, std::move(selected));
    }
    std::set<std::string> packs;
    for (const auto& pack : upstream.packs) packs.insert(pack.id);
    for (const auto& pack : android.packs) {
        if (packs.insert(pack.id).second) upstream.packs.push_back(pack);
    }
    for (const auto& link : android.links) upstream.links.push_back(link);
    return true;
}
