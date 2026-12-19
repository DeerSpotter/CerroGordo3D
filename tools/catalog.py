"""Build the preview browser from one or more extraction artifact directories."""
from pathlib import Path
import json,sys,shutil
from frames import catalog,ROOT
from PIL import Image
out=ROOT/'sheets'
out.mkdir(exist_ok=True)
found={}
for path in sys.argv[1:]:
    for p in Path(path).rglob('result.json'):
        r=json.loads(p.read_text())
        key=r['id']
        if key not in catalog or not r.get('previews'):continue
        jpg=p.parent/(key+'.jpg')
        with Image.open(jpg) as im:
            im.load()
            assert im.size==(800,45*((r['previews']+9)//10))
        shutil.copyfile(jpg,out/jpg.name)
        found[key]={k:r[k] for k in ['id','title','step_seconds','previews']}
missing=set(catalog)-set(found)
if missing:sys.exit('Missing previews: '+', '.join(sorted(missing)))
ordered=[found[i] for i in catalog]
(out/'catalog.json').write_text(json.dumps(ordered,indent=2))
print(len(found),sum(r['previews'] for r in ordered))
