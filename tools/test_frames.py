from frames import decode,catalog
import subprocess,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    src=root/'test.mp4'
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=12:duration=2','-c:v','mpeg4',str(src)],check=True)
    for keep in (False,True):
        dest=root/str(keep)
        assert decode(src,dest,keep)==24
        assert len(list(dest.glob('*.jpg')))==(24 if keep else 1)
        assert len((dest/'frames.csv').read_text().splitlines())==25
assert len(catalog)==len(set(catalog))>0
print('Both retention modes passed')
