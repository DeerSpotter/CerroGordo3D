"""Build depth tiles from atlas sheets. python tools/depth.py /path/to/model_quantized.onnx"""
import base64, json,sys
from pathlib import Path
import cv2 as cv
import numpy as np
import onnxruntime as ort
cv.setNumThreads(1)
sets={'6c7MiqYdTEw':[37,174],'JJSTBl8fFwA':[42,199],'c-J86GBpSM0':[40,152],'eGgMfDTcum8':[15,102],'QUvLJ4larbQ':[30,162],'U6mL8WD4Cd8':[25,160],'JYLC_Q286i8':[17,41],'Pm2igmKNd6w':[28,200],'94vMv7hCKYo':[22,146],'TKi1de9UuB8':[10,220]}
opt=ort.SessionOptions()
opt.intra_op_num_threads=3
session=ort.InferenceSession(sys.argv[1],opt)
dest=Path('depth')
dest.mkdir(exist_ok=True)
sift=cv.SIFT_create(nfeatures=500,contrastThreshold=.015)
def frames(id):
    w,h,n,a,b,ms,tiles=json.loads(Path('episodes/'+id+'.js').read_text().split('=',1)[1].rstrip(';\n'))
    for src in tiles:
        im=cv.imdecode(np.frombuffer(base64.b64decode(src.split(',')[1]),np.uint8),1)
        for y in range(im.shape[0]//h):
            for x in range(a):
                yield im[y*h:y*h+h,round(x*im.shape[1]/a):round((x+1)*im.shape[1]/a)]
def match(prev,cur):
    if prev is None:return
    k,a=prev;l,b=cur
    if a is None or b is None or min(len(a),len(b))<15:return
    matches=[m for m,n in cv.BFMatcher().knnMatch(a,b,k=2) if m.distance<.72*n.distance]
    if len(matches)<15:return
    u,v=[np.float32(x) for x in ([k[m.queryIdx].pt for m in matches],[l[m.trainIdx].pt for m in matches])]
    H,mask=cv.findHomography(u,v,cv.RANSAC,2.5)
    if H is None or mask.sum()<14 or mask.mean()<.65:return
    area=cv.contourArea(cv.convexHull(v[mask.ravel()>0]))/(320*180)
    if area<.12:return
    return dict(H=H.round(7).flatten().tolist(),inliers=int(mask.sum()),coverage=round(area,2))
for id,(start,end) in sets.items():
    grid=np.zeros((90*((end-start)//10+1),1600),np.uint8)
    pairs={}
    prev=None
    for i,im in enumerate(frames(id)):
        if i<start:continue
        if i>end:break
        rgb=cv.resize(im,(280,154),interpolation=cv.INTER_CUBIC)[:,:,::-1]
        x=((rgb/255.-[.485,.456,.406])/[.229,.224,.225]).astype('float32')
        d=session.run(None,{'pixel_values':x.transpose(2,0,1)[None]})[0][0]
        lo,hi=np.percentile(d,[1,99])
        d=(np.clip((d-lo)/max(.001,hi-lo),0,1)*255).astype('uint8')
        y,x=divmod(i-start,10)
        grid[y*90:y*90+90,x*160:x*160+160]=cv.resize(d,(160,90),interpolation=cv.INTER_AREA)
        cur=sift.detectAndCompute(cv.cvtColor(cv.resize(im,(320,180)),cv.COLOR_BGR2GRAY),None)
        result=match(prev,cur)
        if result:pairs[i]=result
        prev=cur
    assert i>=end
    cv.imwrite(str(dest/(id+'.png')),grid)
    (dest/(id+'.json')).write_text(json.dumps([start,end,pairs]))
    print(id,start,end,list(pairs),flush=True)
