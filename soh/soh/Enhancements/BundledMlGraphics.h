#pragma once
#include <algorithm>
#include <cctype>
#include <filesystem>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>

namespace BundledMlGraphics {
struct Pack { int priority; std::string kind, name; std::filesystem::path path; std::string origin; };
inline std::vector<Pack> Read(const std::filesystem::path& index) {
    std::vector<Pack> packs;
    std::ifstream input(index);std::string line;
    if(!std::getline(input,line) || line.size()!=78 || line.substr(0,14)!="unbound-ml-v1\t" ||
       !std::all_of(line.begin()+14,line.end(),[](unsigned char c){return std::isxdigit(c);}))return packs;
    auto root=index.parent_path().parent_path();std::set<std::string> names;
    while(std::getline(input,line)) {
        std::vector<std::string> fields;std::istringstream row(line);std::string value;
        while(std::getline(row,value,'\t'))fields.push_back(value);
        if(fields.size()!=7 || (fields[1]!="graphics" && fields[1]!="code") || fields[2].empty())return {};
        if(!std::all_of(fields[2].begin(),fields[2].end(),[](unsigned char c){return std::isalnum(c)||c=='-'||c=='_';}) ||
           !names.insert(fields[2]).second)return {};
        std::filesystem::path relative(fields[3]);
        if(relative.is_absolute() || relative.filename()!=fields[2]+".o2r" ||
           !(fields[3].starts_with("mods/") || fields[3].starts_with(".bundled-mods/packs/")))return {};
        for(const auto& component:relative)if(component=="..")return {};
        std::error_code error;auto path=root/relative;
        if(!std::filesystem::is_regular_file(path,error)||error)return {};
        try { packs.push_back({std::stoi(fields[0]),fields[1],fields[2],path,fields[6]}); } catch(...) { return {}; }
    }
    std::stable_sort(packs.begin(),packs.end(),[](const auto& a,const auto& b){return a.priority<b.priority;});
    return packs;
}
inline bool IsReloaded(const std::string& name) {
    std::string normalized;
    for(unsigned char c:name)if(std::isalnum(c))normalized.push_back(static_cast<char>(std::tolower(c)));
    const std::string prefix="ootreloaded";
    if(!normalized.starts_with(prefix))return false;
    auto suffix=normalized.substr(prefix.size());
    if(suffix.empty()||suffix=="hd"||suffix=="4k"||suffix=="uhd")return true;
    if(suffix.size()<2||suffix[0]!='v'||!std::isdigit(static_cast<unsigned char>(suffix[1])))return false;
    size_t end=1;while(end<suffix.size()&&std::isdigit(static_cast<unsigned char>(suffix[end])))end++;
    auto tail=suffix.substr(end);
    return tail.empty()||tail=="hd"||tail=="uhd"||(tail=="k"&&suffix[end-1]=='4');
}
inline std::vector<std::string> Order(const std::vector<std::string>& existing,const std::vector<Pack>& packs) {
    if(packs.empty())return existing;
    std::vector<std::string> result;std::set<std::string> seen,graphics;
    for(const auto& pack:packs)if(pack.kind=="graphics")graphics.insert(pack.name);
    auto add=[&](const std::string& name){if(seen.insert(name).second)result.push_back(name);};
    for(const auto& name:existing)if(IsReloaded(name))add(name);
    for(const auto& pack:packs)if(pack.kind=="graphics")add(pack.name);
    for(const auto& name:existing)if(!IsReloaded(name)&&!graphics.contains(name))add(name);
    for(const auto& pack:packs)if(pack.kind=="code")add(pack.name);
    return result;
}
inline bool IsManaged(const Pack& pack) {
    return pack.origin=="reused" || pack.origin=="bundled" || pack.origin.starts_with("bundled:");
}
// Apple support lives in the signed app bundle. Keep downloaded graphics and
// user replacements while upgrading the built-in managed defaults.
inline std::vector<Pack> WithEmbedded(std::vector<Pack> existing, const std::vector<Pack>& embedded) {
    std::erase_if(existing, [](const Pack& pack) { return pack.kind == "code"; });
    for (const auto& pack : embedded) {
        if (pack.kind != "graphics") continue;
        auto previous = std::find_if(existing.begin(), existing.end(), [&](const Pack& item) {
            return item.name == pack.name;
        });
        if (previous != existing.end() && !IsManaged(*previous)) continue;
        std::erase_if(existing, [&](const Pack& item) { return item.name == pack.name; });
        existing.push_back(pack);
    }
    std::stable_sort(existing.begin(), existing.end(), [](const Pack& a, const Pack& b) {
        return a.priority < b.priority;
    });
    return existing;
}
// A custom replacement (origin=user) remains a user mod even if it has the
// same name as a bundled pack. Matching legacy copies reused by setup are managed.
inline std::vector<std::string> UserEditable(const std::vector<std::string>& order,const std::vector<Pack>& packs) {
    std::set<std::string> managed;
    for(const auto& pack:packs)if(IsManaged(pack))managed.insert(pack.name);
    std::vector<std::string> result;
    for(const auto& name:order)if(!managed.contains(name))result.push_back(name);
    return result;
}
// Keep hidden support slots intact while applying edits to the visible rows.
// Loading and persistence still receive the complete, normalized archive order.
inline std::vector<std::string> MergeUserOrder(const std::vector<std::string>& previous,
                                             const std::vector<std::string>& edited,const std::vector<Pack>& packs) {
    const auto users=UserEditable(edited,packs);
    std::set<std::string> managed;
    for(const auto& pack:packs)if(IsManaged(pack))managed.insert(pack.name);
    std::vector<std::string> merged;size_t next=0;
    for(const auto& name:previous) {
        if(managed.contains(name))merged.push_back(name);
        else if(next<users.size())merged.push_back(users[next++]);
    }
    while(next<users.size())merged.push_back(users[next++]);
    return Order(merged,packs);
}
} // namespace BundledMlGraphics
