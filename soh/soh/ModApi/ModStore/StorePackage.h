#pragma once
#include <filesystem>
#include <string>

// Empty error means portable assets or a package with a real ARM64 Android binary.
std::string ModStore_AndroidPackageError(const std::filesystem::path& package);
