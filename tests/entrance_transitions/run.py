"""Exercise title/file-select markers and normal transition audio against the production bounds helper."""
from pathlib import Path
import argparse, subprocess, tempfile
p=argparse.ArgumentParser();p.add_argument('--scratch',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[2]
fixture=r'''#include "soh/unbound/EntranceTransition.h"
#include <assert.h>
#include <limits.h>
#include <stdlib.h>
int main(void) {
    EntranceInfo* table=calloc(4,sizeof(*table));
    table[0].field=ENTRANCE_INFO_CONTINUE_BGM_FLAG;
    table[2].field=ENTRANCE_INFO_CONTINUE_BGM_FLAG;
    const int invalid[]={-17,-1,INT_MIN,INT_MAX,4,65535};
    for(unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);i++) {
        assert(!Entrance_TransitionContinuesBgm(table,4,invalid[i],0));
        assert(!Entrance_TransitionContinuesBgm(table,4,invalid[i],7));
        assert(!Entrance_TransitionContinuesBgm(table,4,0,invalid[i]));
    }
    for(int entrance=0;entrance<4;entrance++) {
        for(int layer=0;layer<4;layer++) {
            int row=entrance+layer;
            assert(Entrance_TransitionContinuesBgm(table,4,entrance,layer)==(row==0||row==2));
        }
    }
    assert(!Entrance_TransitionContinuesBgm(NULL,4,0,0));
    assert(!Entrance_TransitionContinuesBgm(table,0,0,0));
    assert(!Entrance_TransitionContinuesBgm(table,-1,0,0));
    free(table);
}
'''
a.scratch.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory(dir=a.scratch,prefix='entrance-transition-') as d:
    d=Path(d);(d/'fixture.c').write_text(fixture)
    flags=['-std=c11','-fsanitize=address,undefined','-DF3DEX_GBI_2','-DGBI_S32_VTX=1','-DGBI_FLOAT_MTX=1','-DCONTROLLERBUTTONS_T=uint32_t']
    flags += [f'-I{r/x}' for x in ['soh','soh/include','soh/src','soh/assets','libultraship/include']]
    subprocess.run(['cc',*flags,str(d/'fixture.c'),'-o',str(d/'fixture')],check=True)
    subprocess.run([str(d/'fixture')],check=True)
print('Passed: title/file-select sentinels, invalid scene layers, integer extremes, empty tables and valid transition audio flags under ASan/UBSan.')
