"""Prepare an local or YouTube walk and run one installed mesh backend."""
import argparse,json,subprocess,sys
from pathlib import Path
import cv2
import numpy as np

def inspect(clip):
    capture=cv2.VideoCapture(str(clip))
    fps=capture.get(cv2.CAP_PROP_FPS)
    n=0
    cuts=[]
    prev=None
    while True:
        ok,im=capture.read()
        if not ok: break
        gray=cv2.cvtColor(cv2.resize(im,(192,108)),cv2.COLOR_BGR2GRAY)
        if prev is not None:
            delta=cv2.absdiff(gray,prev)
            if delta.mean()>42 and (delta>25).mean()>.5: cuts.append(round(n/fps,3))
        prev=gray
        n+=1
    capture.release()
    if n<15 or fps<=0: raise ValueError('Need at least 15 decoded frames')
    return dict(frames=n,fps=fps,possible_cuts_seconds=cuts)

def validate(mesh):
    import trimesh
    m=trimesh.load(mesh,process=False)
    if isinstance(m,trimesh.Scene):m=m.to_geometry()
    if not isinstance(m,trimesh.Trimesh) or len(m.faces)==0 or not np.isfinite(m.vertices).all() or not m.area>0:
        raise ValueError('Expected a non-empty triangle mesh with finite vertices')
    return dict(vertices=len(m.vertices),faces=len(m.faces))

def pipe_section(command, clip):
    """Remux a bounded video stream and require both processes to succeed."""
    with subprocess.Popen(command, stdout=subprocess.PIPE) as producer:
        try:
            decoder=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror',
                                    '-i','pipe:0','-map','0:v:0','-an','-c:v','copy',
                                    str(clip)],stdin=producer.stdout)
        finally:
            producer.stdout.close()
        status=producer.wait()
        if status or decoder.returncode:
            sys.exit(f'Stream failed (producer={status}, FFmpeg={decoder.returncode})')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('video',help='Local path or YouTube URL')
    p.add_argument('destination',type=Path)
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--duration',type=float,required=True)
    p.add_argument('--stream',action='store_true',help='Pipe a YouTube section directly to FFmpeg')
    p.add_argument('--frames',type=int,default=40)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--humanoid',type=Path,help='Path to installed humanoid-video-to-3D checkout')
    group.add_argument('--recon3d',action='store_true')
    a=p.parse_args()
    if a.start<0 or a.duration<=0 or a.frames<15:p.error('Use a positive duration, nonnegative start and 15 or more frames')
    out=a.destination.resolve()
    out.mkdir(parents=True,exist_ok=False)
    clip=out/'walk.mp4'
    from urllib.parse import urlsplit
    url=urlsplit(a.video)
    remote=url.scheme in ('http','https')
    if a.stream and not remote:p.error('--stream requires a YouTube URL')
    if remote:
        if url.hostname not in {'youtube.com','www.youtube.com','m.youtube.com','youtu.be'}:
            p.error('Expected a YouTube URL')
        source=out/'section.mp4'
        command=[sys.executable,'-m','yt_dlp','--no-playlist','--js-runtimes','node',
                        '-f','bv*[ext=mp4]','--download-sections',f'*{a.start}-{a.start+a.duration}',
                        '--force-keyframes-at-cuts','-o','-' if a.stream else str(source),'--',a.video]
        if a.stream:
            pipe_section(command,clip)
            source=clip
        else:
            subprocess.run(command,check=True)
        if source.stat().st_size<=500*1024:
            sys.exit('Downloaded section did not exceed 500 KiB')
    else:
        source=Path(a.video).resolve()
    if not a.stream:
        subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-ss',str(0 if remote else a.start),'-i',str(source),'-t',str(a.duration),'-map','0:v:0','-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',str(clip)],check=True)
    report=inspect(clip)
    report.update(source=a.video if remote else source.name,start=a.start,requested_seconds=a.duration,scale='unverified')
    def save():
        (out/'walk.json').write_text(json.dumps(report,indent=2))
    save()
    if report['frames']/report['fps']+.25<a.duration:sys.exit('Video ends before the requested clip does')
    if report['possible_cuts_seconds']:sys.exit('Check possible transitions in walk.json and select a shorter continuous shot')
    target=out/'model'
    count=str(min(a.frames,report['frames']))
    if a.humanoid:
        root=a.humanoid.resolve()
        cmd=[sys.executable,str(root/'run.py'),str(clip),'--frames',count,'--mesh','--mesh-method','tsdf','--no-viewer','--no-turntable','--output',str(target)]
        mesh=target/'scene_mesh.ply'
    elif a.recon3d:
        root=out
        cmd=['recon3d','run',str(clip),'--mesh','--pose-method','vggt','--max-frames',count,'--fps',str(max(2,int(count)/a.duration)),'--no-viewer','--output',str(target)]
        mesh=target/'scene.obj'
    else:
        print('Prepared clip only',clip)
        return
    report['backend']='humanoid-video-to-3D' if a.humanoid else 'recon3d'
    save()
    subprocess.run(cmd,cwd=root,check=True)
    report.update(validate(mesh))
    save()
    print(mesh)
if __name__=='__main__':main()
