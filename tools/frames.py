"""Decode full videos one by one. Preview fallback is tracked separately."""
import argparse, json, re, subprocess, sys, tempfile, traceback
from pathlib import Path
from PIL import Image
from io import BytesIO
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import base64
ROOT=Path(__file__).resolve().parents[1]
catalog=json.loads((ROOT/'videos.json').read_text())
def fetch(url):
    with urlopen(url, timeout=35) as r:
        return r.read()
def sample(vid):
    local=ROOT/'episodes'/(vid+'.js')
    if local.exists():
        w,h,n,a,b,ms,data=json.loads(local.read_text().split('=',1)[1].rstrip(';\n'))
        imgs=[base64.b64decode(x.split(',',1)[1]) for x in data]
    else:
        page=fetch('https://www.youtube.com/watch?v='+vid).decode()
        obj=json.JSONDecoder().raw_decode(page.split('var ytInitialPlayerResponse = ')[1])[0]
        template,*levels=obj['storyboards']['playerStoryboardSpecRenderer']['spec'].split('|')
        i=next(i for i,l in enumerate(levels) if int(l.split('#')[5])>0)
        *dims,name,sig=levels[i].split('#')
        w,h,n,a,b,ms=map(int,dims)
        urls=[template.replace('$L',str(i)).replace('$N',name).replace('$M',str(j))+'&sigh='+sig for j in range((n+a*b-1)//(a*b))]
        imgs=list(map(fetch,urls))
    count=0
    for raw in imgs:
        im=Image.open(BytesIO(raw)).convert('RGB')
        for j in range(min(n-count,a*b)):
            x,y=j%a,j//a
            yield count*ms/1000,im.crop((round(x*im.width/a),y*h,round((x+1)*im.width/a),(y+1)*h))
            count+=1
    if count!=n: raise ValueError('Incomplete storyboard')
def save_samples(vid,folder):
    rows=list(sample(vid))
    if not rows: raise ValueError('No previews')
    sheet=Image.new('RGB',(800,45*((len(rows)+9)//10)))
    for i,(t,img) in enumerate(rows):
        sheet.paste(img.resize((80,45)),(i%10*80,i//10*45))
    sheet.save(folder/(vid+'.jpg'),quality=80)
    return dict(previews=len(rows),step_seconds=rows[1][0] if len(rows)>1 else None)
def decode(src,dest,keep=False):
    dest.mkdir(exist_ok=True,parents=True)
    # FFmpeg's MJPEG encoder writes concatenated JPEGs with byte-stuffed entropy data.
    # Consume each JPEG immediately so long videos don't fill the runner disk.
    command=['ffmpeg','-nostdin','-v','error','-xerror','-i',str(src),'-map','0:v:0','-vsync','0','-q:v','4','-c:v','mjpeg','-f','image2pipe','pipe:1']
    count=0
    buffer=bytearray()
    with (dest/'frames.csv').open('w') as f, subprocess.Popen(command,stdout=subprocess.PIPE) as proc:
        f.write('frame,bytes,gray8x8_hex\n')
        try:
            while chunk:=proc.stdout.read(262144):
                buffer.extend(chunk)
                while (end:=buffer.find(b'\xff\xd9'))>=0:
                    jpeg=bytes(buffer[:end+2])
                    del buffer[:end+2]
                    if not jpeg.startswith(b'\xff\xd8'): raise ValueError('Invalid JPEG stream')
                    count+=1
                    with Image.open(BytesIO(jpeg)) as img:
                        img.draft('L',(64,64))
                        pixels=img.convert('L').resize((8,8)).tobytes().hex()
                    f.write(f'{count},{len(jpeg)},{pixels}\n')
                    if keep or (count-1)%300==0:
                        (dest/f'frame_{count:07d}.jpg').write_bytes(jpeg)
                if len(buffer)>32000000: raise ValueError('Missing JPEG end marker')
            code=proc.wait()
            if code: raise subprocess.CalledProcessError(code,command)
            if buffer or not count: raise ValueError('Incomplete or empty JPEG stream')
        except BaseException:
            proc.kill()
            raise
    return count
def run(vid,out,preview_only,keep):
    if not re.fullmatch('[A-Za-z0-9_-]{11}',vid): raise ValueError(vid)
    folder=out/vid
    folder.mkdir(parents=True,exist_ok=False)
    r={'id':vid,'title':catalog[vid],'frames':0}
    if not preview_only:
        try:
            with tempfile.TemporaryDirectory() as work:
                src=Path(work)/'video.mp4'
                subprocess.run([sys.executable,'-m','yt_dlp','--compat-options','no-certifi','--no-playlist','--no-progress','--no-simulate','--js-runtimes','node','--retries','1','--extractor-retries','1','--socket-timeout','20','-f','bv[height<=720][ext=mp4]/b[height<=720][ext=mp4]/bv[height<=720]','-o',str(src),'https://www.youtube.com/watch?v='+vid],check=True,timeout=900)
                if src.stat().st_size<=500000: raise ValueError('Download <= 500 KB')
                r['frames']=decode(src,folder/'full',keep)
        except Exception as e:
            traceback.print_exc()
            r['error']=str(e)
    try:r.update(save_samples(vid,folder))
    except Exception as e:
        traceback.print_exc()
        r['preview_error']=str(e)
    r['status']='full' if r['frames'] else 'preview' if r.get('previews') else 'failed'
    (folder/'result.json').write_text(json.dumps(r,indent=2))
    print(vid,r['status'],r.get('previews'),flush=True)
    return r
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--preview-only',action='store_true')
    p.add_argument('--keep',action='store_true')
    p.add_argument('--shard',type=int,default=0)
    p.add_argument('--total',type=int,default=1)
    p.add_argument('--id',choices=list(catalog))
    p.add_argument('--out',type=Path,default=Path('output'))
    args=p.parse_args()
    ids=[args.id] if args.id else list(catalog)[args.shard::args.total]
    with ThreadPoolExecutor(6 if args.preview_only else 1) as pool:
        results=list(pool.map(lambda v:run(v,args.out,args.preview_only,args.keep),ids))
    (args.out/'report.json').write_text(json.dumps(results,indent=2))
    if any(r['status']=='failed' or (not args.preview_only and not r['frames']) for r in results):sys.exit(1)
