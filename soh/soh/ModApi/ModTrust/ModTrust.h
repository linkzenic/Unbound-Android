#pragma once

#include <cstddef>
#include <memory>
#include <optional>
#include <string>
#include <vector>
#include <filesystem>

namespace Ship {
class Archive;
}

enum class ModTrustState {
    Verified,
    Unsigned,
    Invalid,
};

struct ModProvenance {
    ModTrustState state = ModTrustState::Unsigned;
    std::string repository;
    std::string commit;
    std::string author;
    std::string workflowRun;
    std::string contentHash;
    std::string problem;
};

enum class SignedDocumentKind {
    Catalog,
    Release,
    AndroidCatalog,
};

ModProvenance ModTrust_Verify(Ship::Archive& archive);
std::optional<std::string> ModTrust_OpenSignedDocument(const std::string& document, SignedDocumentKind kind);
std::string ModTrust_HashBytes(const void* data, size_t size);
std::string ModTrust_HashFile(const std::filesystem::path& path);
std::vector<std::string> ModTrust_ListUnusualImports(const std::vector<char>& binary);
std::string ModTrust_Describe(const ModProvenance& provenance);
