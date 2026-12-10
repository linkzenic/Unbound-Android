from pathlib import Path
import json,zipfile,concurrent.futures,urllib.parse,subprocess,hashlib
import argparse
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);a=p.parse_args();w=a.work;base=set()
for name in ['oot.o2r','oot-unbound.o2r']:
 with zipfile.ZipFile(w/'base'/name) as z:base.update(z.namelist())
mapped=set() # Shared paths are filtered below; the builder preserves prior mappings.
d=json.loads((w/'reloaded/ml-hash-probe.json').read_text());arts={o['sha']:o for r in d['records'] if r['verified_options'] and r['source'] not in base and r['source'] not in mapped for o in r['verified_options']}
folder=w/'reloaded/ml-art';folder.mkdir(exist_ok=True)
commit='2340c033932f5ea0a9e62ce0eb2edb7baf680fc4'
def fetch(item):
 sha,r=item;p=folder/(sha+'.png')
 if not p.exists():
  url='https://raw.githubusercontent.com/GhostlyDark/OoT-Reloaded/'+commit+'/'+urllib.parse.quote(r['path'],safe='/')
  subprocess.run(['curl','--retry','2','--max-time','60','-fLsS',url,'-o',str(p)],check=True)
 b=p.read_bytes();assert b.startswith(b'\x89PNG');assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==sha
 return len(b)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:sizes=list(ex.map(fetch,arts.items()))
print(json.dumps({'unique_images':len(sizes),'downloaded_bytes':sum(sizes),'commit':commit}))
