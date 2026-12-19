"""Export reviewed diagram pairs after overlap.py. Do not infer physical revisits."""
import cv2 as cv,json,numpy as np
from pathlib import Path
choices={('c-J86GBpSM0',64,'QUvLJ4larbQ',62):'Union and Jefferson section',
         ('TKi1de9UuB8',63,'Pm2igmKNd6w',178):'Longitudinal section'}
rows=[]
for a,i,b,j,n,p in json.loads(Path('candidates.json').read_text()):
    if (a,i,b,j) not in choices:continue
    p=np.array(p)
    H,_=cv.findHomography(p[:,2:]*2,p[:,:2]*2,0)
    marks=[]
    for pt in p:
        if all(min(np.linalg.norm(pt[:2]-r[:2]),np.linalg.norm(pt[2:]-r[2:]))>26 for r in marks):
            marks.append(pt)
        if len(marks)==5:break
    rows.append([a,i,b,j,n,np.array(marks).tolist(),choices[a,i,b,j],H.flatten().tolist()])
assert len(rows)==2
Path('matches.js').write_text('const matches='+json.dumps(rows)+';')
