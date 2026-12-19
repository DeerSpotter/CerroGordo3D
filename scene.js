'use strict';
const $=id=>document.getElementById(id),canvas=document.querySelector('canvas');
const r=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true}),camera=new THREE.PerspectiveCamera(48,1,.001,100);
const scene=new THREE.Scene(),controls=new MeshIO.OrbitControls(camera,canvas);
r.setPixelRatio(Math.min(2,devicePixelRatio));
scene.add(new THREE.HemisphereLight(0xffffff,0xb8b1aa,1.85));
const light=new THREE.DirectionalLight(0xfff8e9,1.5);light.position.set(3,5,4);scene.add(light);
let model,wire=false;
function render(){r.render(scene,camera)}
function fit(){
 controls.target.set(0,0,0);
 camera.position.set(.26,.16,2.85/Math.min(camera.aspect,1));controls.update();render()
}
controls.addEventListener('change',render);
new ResizeObserver(()=>{
 const w=canvas.clientWidth,h=canvas.clientHeight;
 r.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();fit()
}).observe(canvas.parentElement);
$('fit').onclick=fit;
$('wire').onclick=()=>{
 wire=!wire;$('wire').setAttribute('aria-pressed',wire);
 model?.traverse(m=>{if(m.isMesh)m.material.wireframe=wire});render()
};
function release(obj){obj.traverse(m=>{m.geometry?.dispose();if(m.material)for(const mat of [].concat(m.material))mat.dispose()})}
async function openMesh(file){
 if(!file)return;
 $('state').textContent='Reading mesh…';
 let obj;
 try{
  if(/\.ply$/i.test(file.name)){
   const geo=new MeshIO.PLYLoader().parse(await file.arrayBuffer());
   if(!geo.index)throw Error('PLY has no indexed triangles. Export the mesh instead of the point cloud.');
   obj=new THREE.Mesh(geo)
  }else if(/\.obj$/i.test(file.name))obj=new MeshIO.OBJLoader().parse(await file.text());
  else throw Error('Choose a PLY or OBJ mesh.');
  let faces=0;
  obj.traverse(m=>{
   if(!m.isMesh)return;
   const g=m.geometry;
   faces+=(g.index||g.attributes.position).count/3;
   if(!g.attributes.normal)g.computeVertexNormals();
   for(const mat of [].concat(m.material))mat.dispose();
   m.material=new THREE.MeshStandardMaterial({vertexColors:!!g.attributes.color,color:g.attributes.color?0xffffff:0xb4c8cd,side:THREE.DoubleSide,roughness:.94,wireframe:wire})
  });
  const sphere=new THREE.Box3().setFromObject(obj).getBoundingSphere(new THREE.Sphere());
  if(!faces||!isFinite(sphere.radius)||sphere.radius<=0)throw Error('Missing or invalid triangle geometry.');
  obj.position.copy(sphere.center).multiplyScalar(-1/sphere.radius);
  obj.scale.setScalar(1/sphere.radius);
  if(model){scene.remove(model);release(model)}
  model=obj;scene.add(model);fit();$('drop').hidden=true;
  $('state').textContent=file.name+' · '+faces.toLocaleString()+' triangles · normalized display scale';
 }catch(e){if(obj&&obj!==model)release(obj);$('state').textContent=e.message}
}
$('file').onchange=e=>openMesh(e.target.files[0]);
window.ondragover=e=>e.preventDefault();
window.ondrop=e=>{e.preventDefault();openMesh(e.dataTransfer.files[0])};
