"""Exercise actual default-setting readers without requiring a connected controller."""
import argparse
from pathlib import Path
import subprocess
root = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--scratch', type=Path, required=True)
a = p.parse_args()
s = (root / 'soh/soh/Enhancements/controls/MobileGyro.cpp').read_text()
def function(name):
    start = s.index('bool ' + name + '(')
    opening = s.index('{', start)
    depth, end = 1, opening + 1
    while depth:
        depth += (s[end] == '{') - (s[end] == '}')
        end += 1
    return s[start:end]
fixture = r'''
#include <cassert>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <cstdio>
std::unordered_map<std::string,int> settings;
std::string Key(uint8_t port) { return "gyro" + std::to_string(port); }
std::string SourceKey(uint8_t port) { return "source" + std::to_string(port); }
int CVarGetInteger(const char* key, int fallback) { auto it=settings.find(key); return it==settings.end()?fallback:it->second; }
@FUNCTIONS@
int main() {
    assert(Enabled(0) && UsesController(0) && settings.empty());
    settings["gyro0.Enabled"] = 0; settings["source0"] = 0;
    assert(!Enabled(0) && !UsesController(0));
    assert(Enabled(1) && UsesController(1));
    settings["gyro0.Enabled"] = 1; settings["source0"] = 1;
    assert(Enabled(0) && UsesController(0));
    puts("PASS: gyro defaults on/controller; explicit disable and built-in choices are preserved per port");
}
'''.replace('@FUNCTIONS@', function('Enabled') + '\n' + function('UsesController'))
a.scratch.mkdir(parents=True, exist_ok=True)
cpp = a.scratch / 'gyro_defaults.cpp'
cpp.write_text(fixture)
exe = a.scratch / 'gyro_defaults'
subprocess.run(['c++', '-std=c++20', str(cpp), '-o', str(exe)], check=True)
subprocess.run([str(exe)], check=True)
