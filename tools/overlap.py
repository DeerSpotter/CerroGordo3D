"""Run from the atlas root. Rank cross-episode image correspondences for visual review."""
import numpy as np, cv2 as cv, json,base64
from pathlib import Path
from collections import Counter
cv.setNumThreads(2)
cv.setRNGSeed(17)
def frames(id):
    w,h,n,a,b,ms,tiles=json.loads(Path('episodes/'+id+'.js').read_text().split('=',1)[1].rstrip(';\n'))
    for src in tiles:
        im=cv.imdecode(np.frombuffer(base64.b64decode(src.split(',')[1]),np.uint8),1)
        for y in range(im.shape[0]//h):
            for x in range(a):
                yield im[y*h:y*h+h,round(x*im.shape[1]/a):round((x+1)*im.shape[1]/a)]
sift=cv.SIFT_create(nfeatures=220,contrastThreshold=.012)
samples=[]
for path in sorted(Path('depth').glob('*.json')):
    key=path.stem
    lo,hi,_=json.loads(path.read_text())
    for i,img in enumerate(frames(key)):
        if lo<=i<=hi:
            im=cv.resize(img,(320,180))
            k,d=sift.detectAndCompute(im,None)
            if len(k)>15:samples.append((key,i,im,np.float32([p.pt for p in k]),d))
print(len(samples),flush=True)
idx=cv.FlannBasedMatcher(dict(algorithm=1,trees=4),dict(checks=36))
idx.add([s[-1] for s in samples]);idx.train()
pairs=[]
for j,(key,i,im,k,d) in enumerate(samples):
    votes=Counter(m.imgIdx for row in idx.knnMatch(d,k=5) for m in row if m.imgIdx<j and samples[m.imgIdx][0]!=key)
    for t,v in votes.most_common(5):
        if v<7:continue
        other,n,img,l,b=samples[t]
        good=[m for m,r in cv.BFMatcher().knnMatch(d,b,k=2) if m.distance<.77*r.distance]
        unique=[]
        for m in sorted(good,key=lambda m:m.distance):
            if all(np.linalg.norm(k[m.queryIdx]-k[r.queryIdx])>3 and np.linalg.norm(l[m.trainIdx]-l[r.trainIdx])>3 for r in unique):
                unique.append(m)
        good=unique
        if len(good)<8:continue
        x,y=np.float32([(k[m.queryIdx],l[m.trainIdx]) for m in good]).transpose(1,0,2)
        H,mask=cv.findHomography(x,y,cv.RANSAC,2.5)
        if H is None or mask.sum()<8:continue
        x,y=x[mask.ravel()>0],y[mask.ravel()>0]
        area=min(cv.contourArea(cv.convexHull(a)) for a in (x,y))/57600
        if area>.04:pairs.append((len(x),j,t,area,np.column_stack([x,y]).round(1).tolist()))
pairs.sort(reverse=True)
print(len(pairs))
out=[]
for m,(count,j,t,area,pts) in enumerate(pairs):
    a,b=samples[j],samples[t]
    out.append([a[0],a[1],b[0],b[1],count,pts])
    print(m,a[:2],b[:2],count,round(area,2))
Path('candidates.json').write_text(json.dumps(out))
