from pathlib import Path
import json
titles={'JJSTBl8fFwA':('900 · Rail drift',140),'6c7MiqYdTEw':('700 · Pump trip',162),'c-J86GBpSM0':('Union · Mapping trip',101),'eGgMfDTcum8':('200 · Access investigation',63),'QUvLJ4larbQ':('Jefferson · Descent',61),'U6mL8WD4Cd8':('Omega · Deeper workings',76),'JYLC_Q286i8':('700 · Mineral sampling',21),'Pm2igmKNd6w':('Union · Shaft descent',88),'94vMv7hCKYo':('Omega · Breakthrough',100),'TKi1de9UuB8':('900 · Winter visit',110)}
data={}
for key,(label,n) in titles.items():
    p=Path('depth',key+'.json')
    if p.exists():data[key]=json.loads(p.read_text())+[label,n]
Path('depth/catalog.js').write_text('const catalog='+json.dumps(data)+';\n')
print(len(data),sum(b-a+1 for a,b,*_ in data.values()),sum(len(v[2]) for v in data.values()))
