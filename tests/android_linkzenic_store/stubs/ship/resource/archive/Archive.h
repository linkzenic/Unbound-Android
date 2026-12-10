#pragma once
#include <ship/resource/File.h>
#include <map>
#include <string>
#include <cstdint>
namespace Ship {
class Archive {
 std::map<std::string,std::shared_ptr<File>> files;
 std::map<uint64_t,std::string> names;
public:
 void Add(const std::string& name,const std::vector<char>& bytes){auto f=std::make_shared<File>();f->Buffer=std::make_shared<std::vector<char>>(bytes);files[name]=f;names[names.size()+1]=name;}
 const auto* ListFiles(){return &names;}
 std::shared_ptr<File> LoadFile(const std::string& p){auto i=files.find(p);return i==files.end()?nullptr:i->second;}
};
}
