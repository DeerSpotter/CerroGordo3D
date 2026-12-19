'use strict';
const $=id=>document.getElementById(id),T=THREE,stage=$('stage'),sheets={};
function createRenderer(){
 try{return new T.WebGLRenderer({canvas:stage,alpha:true,antialias:true})}
 catch(error){$('status').textContent='WebGL is required. Use the Mine map link to browse footage.';throw error}
}
const renderer=createRenderer();
renderer.localClippingEnabled=true;
const plane=new T.Plane(new T.Vector3(-1,0,0),.18);
let cut=false;
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
const scene=new T.Scene(),cam=new T.PerspectiveCamera(54,1,.03,80);
let shell,az=.23,el=.09,zoom=1,wire=false,fuse=true,id,i,version=0,frame;
const floor=new T.GridHelper(12,24,0x476b73,0x37515f);
floor.position.set(0,-1.34,-3);
floor.material.transparent=true;
floor.material.opacity=.42;
scene.add(floor);
const cache=new Map(),loaded=new Map();
function image(url){
 if(!cache.has(url)){
  const im=new Image();im.src=url;
  cache.set(url,im.decode().then(()=>im));
  if(cache.size>12)cache.delete(cache.keys().next().value);
 }
 return cache.get(url);
}
function episode(key){
 if(!loaded.has(key))loaded.set(key,new Promise((ok,fail)=>{
  const s=document.createElement('script');s.src='episodes/'+key+'.js';s.onload=ok;s.onerror=()=>fail(Error('Episode unavailable'));document.head.append(s)
 }));
 return loaded.get(key);
}
function canvas(w,h){
 const c=document.createElement('canvas');c.width=w;c.height=h;return c.getContext('2d',{willReadFrequently:true})
}
async function read(key,n){
 await episode(key);
 const [w,h,count,a,b,ms,urls]=sheets[key],j=n-catalog[key][0];
 const [rgb,depth]=await Promise.all([image(urls[Math.floor(n/(a*b))]),image('depth/'+key+'.png')]);
 const color=canvas(320,180),map=canvas(160,90);
 const width=rgb.width/a;
 color.drawImage(rgb,n%a*width,Math.floor(n/a)%b*h,width,h,0,0,320,180);
 map.drawImage(depth,j%10*160,Math.floor(j/10)*90,160,90,0,0,160,90);
 return {color,d:map.getImageData(0,0,160,90).data}
}
function blend(cur,old,pair){
 const m=new T.Matrix3().set(...pair.H).invert().elements;
 const a=cur.color.getImageData(0,0,320,180),b=old.color.getImageData(0,0,320,180).data;
 let accepted=0;
 for(let y=0;y<180;y++)for(let x=0;x<320;x++){
  const w=m[2]*x+m[5]*y+m[8],u=Math.round((m[0]*x+m[3]*y+m[6])/w),v=Math.round((m[1]*x+m[4]*y+m[7])/w);
  if(!(u>=0&&u<320&&v>=0&&v<180))continue;
  const t=(y*320+x)*4,s=(v*320+u)*4,p=((y>>1)*160+(x>>1))*4,q=((v>>1)*160+(u>>1))*4;
  if(Math.abs(cur.d[p]-old.d[q])>30||Math.abs(a.data[t]-b[s])+Math.abs(a.data[t+1]-b[s+1])+Math.abs(a.data[t+2]-b[s+2])>90)continue;
  for(let k=0;k<3;k++)a.data[t+k]=a.data[t+k]*.68+b[s+k]*.32;
  if(!(x%2||y%2))cur.d[p]=cur.d[p]*.68+old.d[q]*.32;
  accepted++;
 }
 cur.color.putImageData(a,0,0);
 return Math.round(100*accepted/57600);
}
function build(){
 if(!frame)return;
 if(shell){shell.children[0].geometry.dispose();shell.children[0].material.dispose();scene.remove(shell);shell.geometry.dispose();shell.material.map.dispose();shell.material.dispose()}
 const geo=new T.BufferGeometry(),pos=[],uv=[],faces=[],scale=+$('strength').value/100;
 function tri(a,b,c){
  const z=[pos[a*3+2],pos[b*3+2],pos[c*3+2]];
  if(Math.max(...z)-Math.min(...z)<.65)faces.push(a,b,c)
 }
 for(let y=0;y<90;y++)for(let x=0;x<160;x++){
  const k=y*160+x,u=x/159,v=1-y/89,d=2.6+scale*(1/(.17+.58*frame.d[k*4]/255)-2.6);
  pos.push((u-.5)*1.76*d,(v-.5)*.99*d,-d);uv.push(u,v);
  if(x&&y){tri(k-161,k-160,k);tri(k-161,k,k-1)}
 }
 geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(faces);
 const tex=new T.CanvasTexture(frame.color.canvas);tex.colorSpace=T.SRGBColorSpace;
 shell=new T.Mesh(geo,new T.MeshBasicMaterial({side:T.DoubleSide,map:tex,wireframe:wire}));
 const edge=[];
 for(let y=0;y<90;y++){
  const k=(y*160+80)*3;
  edge.push(new T.Vector3(pos[k],pos[k+1],pos[k+2]));
 }
 const line=new T.Line(new T.BufferGeometry().setFromPoints(edge),new T.LineBasicMaterial({color:0xf6c67e}));
 shell.add(line);scene.add(shell);render()
}
function render(){
 const w=stage.clientWidth,h=stage.clientHeight;
 renderer.setSize(w,h,false);cam.aspect=w/h;
 const r=(2.6+Math.max(0,1.76/cam.aspect-1)*3.8)/zoom;
 cam.position.set(r*Math.sin(az)*Math.cos(el),r*Math.sin(el),r*Math.cos(az)*Math.cos(el)-2.6);
 if(shell){
  plane.normal.x=az<0?1:-1;plane.constant=0;
  shell.material.clippingPlanes=cut?[plane]:[];
  shell.children[0].visible=cut;
 }
 floor.visible=cut||Math.abs(az)>.36;
 $('cut').setAttribute('aria-pressed',cut);
 cam.lookAt(0,0,-2.6);cam.updateProjectionMatrix();renderer.render(scene,cam);
 $('wire').setAttribute('aria-pressed',wire)
}
function stamp(t){return Math.floor(t/60)+':'+String(t%60).padStart(2,'0')}
async function load(key,n){
 const token=++version;$('export').disabled=true;
 id=key;
 const [start,end,pairs]=catalog[id];i=Math.min(end,Math.max(start,n));
 const pair=pairs[i];$('episode').value=id;
 Object.assign($('seek'),{min:start,max:end,value:i});
 $('prev').disabled=i===start;$('next').disabled=i===end;
 $('match').disabled=!Object.keys(pairs).length;$('fuse').disabled=!pair;
 $('fuse').setAttribute('aria-pressed',!!pair&&fuse);
 $('status').textContent='Loading surface…';$('error').textContent='';
 try{
  const [cur,old]=await Promise.all([read(key,i),pair&&fuse?read(key,i-1):null]);
  if(token!==version)return;
  const t=i*sheets[id][5]/1000;
  $('source').href='https://www.youtube.com/watch?v='+id+'&t='+t+'s';$('source').textContent='▶ '+stamp(t);
  $('ref').src=cur.color.canvas.toDataURL();
  const percent=old?blend(cur,old,pair):0;
  $('status').textContent=(percent?'Two frames · '+percent+'% blended':'Single frame')+' · estimated depth';
  $('info').textContent=pair?pair.inliers+' matching features with '+stamp(t-sheets[id][5]/1000)+'. Blend uses only similar color and depth.':'No qualifying match with the previous frame. Try another timestamp.';
  frame=cur;build();$('export').disabled=false
 }catch(e){if(token!==version)return;if(shell)shell.visible=false;$('error').textContent=e.message;$('status').textContent='Surface unavailable'}
}
$('seek').oninput=e=>load(id,+e.target.value);
$('prev').onclick=()=>load(id,i-1);$('next').onclick=()=>load(id,i+1);
$('match').onclick=()=>{const keys=Object.keys(catalog[id][2]).map(Number);load(id,keys.find(k=>k>i)??keys[0])};
$('fuse').onclick=()=>{fuse=!fuse;load(id,i)};
$('strength').oninput=build;$('wire').onclick=()=>{wire=!wire;build()};
$('cut').onclick=()=>{cut=!cut;if(cut){az=1.06;el=.25;zoom=.57}render()};
$('eye').onclick=()=>{cut=false;az=el=0;zoom=1;render()};
$('orbit').onclick=()=>{az=.77;el=.28;zoom=.62;render()};
function magnify(f){zoom=Math.max(.24,Math.min(3,zoom*f));render()}
$('less').onclick=()=>magnify(.82);$('more').onclick=()=>magnify(1.22);
stage.onwheel=e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*.001))};
const fingers=new Map();
function gap(){const [a,b]=fingers.values();return Math.max(1,Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY))}
stage.onpointerdown=e=>{stage.setPointerCapture(e.pointerId);fingers.set(e.pointerId,e)};
stage.onpointerup=stage.onpointercancel=e=>fingers.delete(e.pointerId);
stage.onpointermove=e=>{
 const p=fingers.get(e.pointerId);if(!p)return;
 const before=fingers.size===2?gap():0;fingers.set(e.pointerId,e);
 if(before)return magnify(gap()/before);
 az-=(e.clientX-p.clientX)*.007;el=Math.min(1.46,Math.max(-1.46,el+(e.clientY-p.clientY)*.007));render()
};
new ResizeObserver(render).observe(stage.parentElement);
for(const [key,item] of Object.entries(catalog))$('episode').add(new Option(item[3],key));
$('episode').onchange=e=>load(e.target.value,catalog[e.target.value][4]);
const query=new URLSearchParams(location.search),key=Object.hasOwn(catalog,query.get('v'))?query.get('v'):'JJSTBl8fFwA';
load(key,query.has('i')?parseInt(query.get('i'))||0:catalog[key][4]);
// Export the complete estimated patch in local units. Clipping only affects the viewer.
$('export').onclick=()=>{
 if(!frame||!shell||!shell.visible)return;
 const xyz=shell.geometry.attributes.position,faces=shell.geometry.index.array;
 const rgb=frame.color.getImageData(0,0,320,180).data;
 const lines=['ply','format ascii 1.0','comment Estimated relative depths. No metric scale.',
  'comment Source '+id+' preview '+i,'element vertex '+xyz.count,'property float x','property float y','property float z',
  'property uchar red','property uchar green','property uchar blue','element face '+faces.length/3,
  'property list uchar int vertex_indices','end_header'];
 for(let n=0;n<xyz.count;n++){
  const p=4*(Math.floor(n/160)*640+n%160*2);
  lines.push([xyz.getX(n),xyz.getY(n),xyz.getZ(n),rgb[p],rgb[p+1],rgb[p+2]].join(' '));
 }
 for(let n=0;n<faces.length;n+=3)lines.push('3 '+faces[n]+' '+faces[n+2]+' '+faces[n+1]);
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([lines.join('\n')+'\n'],{type:'application/octet-stream'}));
 a.download='CerroGordo-'+id+'-'+i+'.ply';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
