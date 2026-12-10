import re,subprocess,tempfile
from pathlib import Path
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--scratch',type=Path,required=True)
args=parser.parse_args()
args.scratch.mkdir(parents=True,exist_ok=True)
root=Path(__file__).resolve().parents[2]
def fn(actor,name):
 s=next((root/'soh/src/overlays/actors'/('ovl_'+actor)).glob('*.c')).read_text()
 m=re.search(r'void '+name+r'\([^;]*?\)\s*\{',s);end=m.end();depth=1
 while depth:depth+=(s[end]=='{')-(s[end]=='}');end+=1
 return s[m.start():end]
profile=(root/'soh/soh/Enhancements/romhacks/NativeHackProfile.h').read_text();profile=profile[profile.index('static inline uint8_t'):]
s=(Path(__file__).parent/'behavior_fixture.c.in').read_text().replace('@PROFILE@',profile)
s=s.replace('@PLATFORMS@','\n'.join(fn('Bg_Ydan_Hasi',n) for n in ['BgYdanHasi_InitWater','BgYdanHasi_SetupThreeBlocks','BgYdanHasi_UpdateThreeBlocks']))
s=s.replace('@BOSS@','\n'.join(fn('Boss_Goma',n) for n in ['BossGoma_SetupCeilingPrepareSpawnGohmas','BossGoma_FloorLandStruckDown','BossGoma_FloorLand','BossGoma_FloorAttackPosture','BossGoma_CeilingSpawnGohmas']))
with tempfile.TemporaryDirectory(dir=args.scratch,prefix='native-behaviors-') as tmp:
 p=Path(tmp);(p/'test.c').write_text(s)
 subprocess.run(['cc','-std=c17','-fsanitize=address,undefined',str(p/'test.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
