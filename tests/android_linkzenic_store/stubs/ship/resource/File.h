#pragma once
#include <memory>
#include <vector>
namespace Ship { struct File { bool IsLoaded=true; std::shared_ptr<std::vector<char>> Buffer; }; }
