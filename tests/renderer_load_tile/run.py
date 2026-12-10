"""Exercise the production LoadTile method with normal/HD metadata under sanitizers."""
from pathlib import Path
import argparse,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('--scratch',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[2]
s=(root/'libultraship/src/fast/interpreter.cpp').read_text();start=s.index('void Interpreter::GfxDpLoadTile(');end=s.index('\n/*static uint8_t color_comb_component',start);method=s[start:end]
fixture=r'''
#include <cassert>
#include <cstdint>
#include <memory>
#include <string>
#include <string_view>
#include <unordered_map>
#include <cstdio>
#define SUPPORT_CHECK(x) assert(x)
#define G_TX_LOADTILE 7
#define G_TEXTURE_IMAGE_FRAC 2
#define G_IM_SIZ_4b 0
#define G_IM_SIZ_8b 1
#define G_IM_SIZ_16b 2
#define G_IM_SIZ_32b 3
struct ResourceInit { std::string Path; };
struct Resource { ResourceInit init; ResourceInit* GetInitData(){ return &init; } };
struct Metadata { float h_byte_scale=1,v_pixel_scale=1; std::shared_ptr<Resource> resource; };
struct Tile { uint32_t tmem_index=0,uls=0,ult=0,lrs=0,lrt=0; };
struct Loaded { uint32_t orig_size_bytes=0,size_bytes=0,full_image_line_size_bytes=0,line_size_bytes=0,tex_flags=0;Metadata raw_tex_metadata;uint8_t* addr=nullptr;bool masked=false,blended=false; };
struct ToLoad { uint32_t siz=2,width=64,tex_flags=0;Metadata raw_tex_metadata;uint8_t* addr=nullptr; };
struct State { Tile texture_tile[8];Loaded loaded_texture[2];ToLoad texture_to_load;bool textures_changed[2]={}; };
struct Mask { void* replacementData=nullptr; };
static std::string_view GetBaseTexturePath(const std::string& p){return p;}
struct Interpreter {State* mRdp;std::unordered_map<std::string_view,Mask> mMaskedTextures;void GfxDpLoadTile(uint8_t,uint32_t,uint32_t,uint32_t,uint32_t);};
@METHOD@
int main(){
 uint8_t pixels[65536]={};
 for(int tile=0;tile<8;++tile)for(int size=0;size<4;++size)for(int hd=0;hd<2;++hd)for(int mask=0;mask<3;++mask){
  State state;state.texture_to_load.addr=pixels;state.texture_to_load.siz=size;
  state.texture_to_load.tex_flags=hd?1:0;state.texture_to_load.raw_tex_metadata.h_byte_scale=hd?4:1;state.texture_to_load.raw_tex_metadata.v_pixel_scale=hd?2:1;
  state.texture_tile[tile].tmem_index=tile%2;
  Interpreter i{&state,{}};
  if(mask){auto r=std::make_shared<Resource>();r->init.Path="alt/model";state.texture_to_load.raw_tex_metadata.resource=r;i.mMaskedTextures.emplace("alt/model",Mask{mask==2?pixels:nullptr});}
  i.GfxDpLoadTile(tile,2<<2,3<<2,9<<2,6<<2);
  int bytes= size==2?2:size==3?4:1;auto& out=state.loaded_texture[tile%2];
  assert(out.orig_size_bytes==8*4*bytes);assert(out.size_bytes==8*4*bytes*(hd?8:1));
  assert(out.line_size_bytes==8*bytes*(hd?4:1));assert(out.full_image_line_size_bytes==64*bytes*(hd?4:1));
  assert(out.addr==pixels+(hd?4*(2*3*64*bytes+2*bytes):(3*64*bytes+2*bytes)));
  assert(state.textures_changed[tile%2]&&!state.textures_changed[1-tile%2]);assert(out.masked==(mask!=0));assert(out.blended==(mask==2));
  assert(state.texture_tile[tile].uls==8&&state.texture_tile[tile].ult==12&&state.texture_tile[tile].lrs==36&&state.texture_tile[tile].lrt==24);
 }
 puts("PASS: production LoadTile, all 8 descriptors, both texture slots, 4 formats, HD scales/offsets and masked replacements (192 cases)");
}
'''.replace('@METHOD@',method)
with tempfile.TemporaryDirectory(prefix='load-tile-',dir=a.scratch) as temp:
 d=Path(temp);(d/'test.cpp').write_text(fixture);subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined',str(d/'test.cpp'),'-o',str(d/'test')],check=True);subprocess.run([str(d/'test')],check=True)
