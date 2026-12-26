'use strict';
// `chassis` comes from the page: variant, family, fan options, sheets, and the drawing sheet of each part.
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const params=new URLSearchParams(location.search),page=$('main'),narrow=matchMedia('(max-width:860px)'),wide=matchMedia('(min-width:1200px)');
// Links published before 2026-12 used ?intake= and ?fan=.
let variant=chassis.legacy[params.get('intake')||params.get('fan')]||(chassis.options[params.get('variant')]?params.get('variant'):chassis.variant);
let meshes=[],selected=null,lift=0;
const label=name=>(name[0].toUpperCase()+name.slice(1)).replace(/(\d)p(\d)/g,'$1.$2').replaceAll('_',' ');
function remember(key,value){value==null?params.delete(key):params.set(key,value);history.replaceState(null,'',params.size?'?'+params:location.pathname)}

// 3D scene
const host=$('#model'),scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(32,1,10,9000);camera.up.set(0,0,1);
scene.add(new THREE.HemisphereLight(0xffffff,0x9aa0aa,.72));
for(const [x,y,z,power] of [[-900,-600,1400,.62],[1000,-900,500,.34],[200,1200,500,.25]]){const light=new THREE.DirectionalLight(0xffffff,power);light.position.set(x,y,z);scene.add(light)}
const renderer=new THREE.WebGLRenderer({antialias:true,alpha:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));host.append(renderer.domElement);
const controls=new THREE.OrbitControls(camera,renderer.domElement);let queued=false;
function draw(){if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;renderer.render(scene,camera)})}}
controls.addEventListener('change',draw);
const box=()=>meshes.reduce((b,m)=>b.union(m.geometry.boundingBox),new THREE.Box3());
// A selected part also shows faintly through whatever covers it.
const glow=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshBasicMaterial({color:'#4460ff',transparent:true,opacity:.3,depthTest:false,depthWrite:false}));glow.renderOrder=1;scene.add(glow);
let direction='perspective';
function view(name){
 direction=name;const b=box();if(b.isEmpty())return;
 const size=b.getSize(new THREE.Vector3()),center=b.getCenter(new THREE.Vector3()),way=new THREE.Vector3(...{perspective:[-.62,-1,.62],front:[0,-1,0],rear:[0,1,0],top:[0,-1e-4,1]}[name]).normalize();
 const across=name==='perspective'?size.length()*.96:size.x,up=name==='perspective'?size.length()*.95:name==='top'?size.y:size.z,half=Math.tan(camera.fov*Math.PI/360);
 const distance=1.12*Math.max(up/2/half,across/2/half/camera.aspect)+(name==='perspective'?0:(name==='top'?size.z:size.y)/2);
 controls.target.copy(center);camera.position.copy(center).addScaledVector(way,distance);controls.update();draw();
 all('[data-view]').forEach(q=>q.setAttribute('aria-pressed',q.dataset.view===name));
}
controls.addEventListener('start',()=>{direction=null;all('[data-view]').forEach(b=>b.setAttribute('aria-pressed',false))});
new ResizeObserver(()=>{if(!host.clientWidth||!host.clientHeight)return;renderer.setSize(host.clientWidth,host.clientHeight);camera.aspect=host.clientWidth/host.clientHeight;camera.updateProjectionMatrix();direction?view(direction):draw()}).observe(host);

const RELEASED=['lid','lid_screws','hold_downs','rear_release','power','mcio','external_route','crossbar'],ROUTES=['power','mcio','hoses','external_route'];
const lifted=()=>$('#lift').getAttribute('aria-pressed')==='true';
function visible(){
 const on=id=>$('#'+id).checked;
 for(const m of meshes){
  const p=m.userData,cover=p.group==='intake_grilles'||p.name.startsWith('Front_cover_')||p.name.startsWith('Front_frame_M4');
  let v=true;
  if(p.role==='reference')v=on(ROUTES.includes(p.group)?'cables':'reference');
  else if(cover)v=on('mesh');
  else if(p.group==='lid')v=on('lid');
  else if(p.group==='crossbar')v=on('crossbar');
  if(!p.file&&!cover&&(p.role==='purchased'||/screw|nut|washer|standoff|spacer|stud/i.test(p.name)))v=v&&on('hardware');
  if(lifted()&&RELEASED.includes(p.group))v=false;
  const clear=(on('transparent')&&['shell','lid'].includes(p.group))||p.group==='oem_reference';
  m.visible=v;Object.assign(m.material,{transparent:clear,opacity:clear?.24:1,depthWrite:!clear});
  m.material.color.set(m===selected?'#4460ff':p.group==='gpus'?'#ff7a1f':p.color);
 }
 glow.visible=!!selected?.visible;if(selected)glow.geometry=selected.geometry;
 draw();
}
function raise(){
 const goal=lifted()?230:0,from=lift,start=performance.now(),time=matchMedia('(prefers-reduced-motion:reduce)').matches?1:450;
 (function step(now){const t=Math.min(1,(now-start)/time),e=1-(1-t)**3;lift=from+(goal-from)*e;meshes.forEach(m=>m.position.z=m.userData.moving?lift:0);glow.position.z=selected?.position.z||0;draw();if(t<1&&goal===(lifted()?230:0))requestAnimationFrame(step)})(start);
}

// The model files call modelReady after assigning window.chassisModel.
window.modelReady=()=>{
 if(document.currentScript.dataset.variant!==variant)return;
 const keep=selected?.userData.name||params.get('part');
 meshes.forEach(m=>{scene.remove(m);m.geometry.dispose();m.material.dispose()});selected=null;
 meshes=chassisModel.map(p=>{
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p.v,3));g.setIndex(p.f);g.computeBoundingBox();
  // Flat shading keeps folded sheet edges crisp; shared vertices would round them off.
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({roughness:.62,metalness:.12,side:THREE.DoubleSide,flatShading:true}));
  delete p.v;delete p.f;m.userData=p;m.position.z=p.moving?lift:0;scene.add(m);return m});
 window.chassisModel=null;
 listParts();if(direction)view(direction);select(meshes.find(m=>m.userData.name===keep)||null);$('#busy').hidden=true;$('#busy').style.display='none';
};
function load(){
 const busy=$('#busy'),s=document.createElement('script');busy.style.display='';busy.hidden=false;
 busy.querySelector('img').src='../'+variant+'/preview.webp';busy.querySelector('p').textContent='Loading the '+chassis.options[variant].name+' model…';
 $('#step').href='../'+variant+'/chassis_assembly.step';$('#cartridgeStep').href='../'+variant+'/gpu_cartridge.step';
 $('#parts').href='../'+variant+'/parts/index.html';$('#crossbarInterface').href='../'+variant+'/crossbar-interface.csv';
 s.src='../'+variant+'/model.js?rev='+chassis.options[variant].revision;s.dataset.variant=variant;s.onload=()=>s.remove();
 s.onerror=()=>{if(s.dataset.variant===variant)busy.querySelector('p').textContent='The model did not load. Check the connection and reload the page.'};document.body.append(s);
}

// Part selection, from the model or from the list
function listParts(){
 const groups=new Map();for(const m of meshes)if(m.userData.file){const f=m.userData.file;groups.has(f)?groups.get(f).push(m):groups.set(f,[m])}
 $('#partList').replaceChildren(...[...groups.values()].map(g=>{
  const item=document.createElement('li'),b=document.createElement('button');b.textContent=g.length>1?label(g[0].userData.name).replace(/ (left|right|\d+)$/,'')+' ('+g.length+')':label(g[0].userData.name);b.parts=g;
  b.onclick=()=>{const i=g.indexOf(selected);select(g[(i+1)%g.length]);if(narrow.matches)$('#stage').scrollIntoView({block:'nearest'})};item.append(b);return item}));
}
function select(mesh){
 selected=mesh;const card=$('#selected');card.hidden=!mesh;remember('part',mesh?.userData.file?mesh.userData.name:null);
 all('#partList button').forEach(b=>b.setAttribute('aria-pressed',b.parts.includes(mesh)));
 if(mesh){
  const p=mesh.userData,add=(tag,text,parent=card)=>{const e=document.createElement(tag);e.textContent=text;parent.append(e);return e};card.replaceChildren();
  // Show the switch that hides a chosen part as on, rather than highlight something invisible.
  if(p.group==='lid')$('#lid').checked=true;if(p.group==='intake_grilles')$('#mesh').checked=true;if(p.group==='crossbar')$('#crossbar').checked=true;
  if(lifted()&&RELEASED.includes(p.group))$('#lift').click();
  add('h2',label(p.name));const size=[0,1,2].map(i=>+(p.bounds[i+3]-p.bounds[i]).toFixed(1));
  add('p',(p.file?'Custom part':p.role==='reference'?'Component shown for fit':'Catalog hardware')+'. '+size.join(' × ')+' mm as installed.');
  if(p.notes)add('p',p.notes.replace(/\bSCS\b/g,'SendCutSend').replace(/\bCRS\b/g,'cold-rolled steel'));
  if(p.file){const actions=add('div','');actions.className='actions';const a=add('a','Download STEP',actions);a.className='button';a.href='../'+variant+'/'+p.file;
   const sheet=chassis.partSheets[p.name];if(sheet){const b=add('button','Drawing sheet '+sheet,actions);b.className='button quiet';b.onclick=()=>{showSheet(sheet);layout(wide.matches?'both':'drawings')}}}
  const close=add('button','×');close.className='close';close.setAttribute('aria-label','Clear selection');close.onclick=()=>select(null);
 }
 glow.position.z=mesh?.position.z||0;visible();
}
let down=null;const canvas=renderer.domElement;
canvas.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);
canvas.addEventListener('pointerup',e=>{
 if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5)return;const b=canvas.getBoundingClientRect(),ray=new THREE.Raycaster();
 ray.setFromCamera(new THREE.Vector2((e.clientX-b.left)/b.width*2-1,1-(e.clientY-b.top)/b.height*2),camera);
 select(ray.intersectObjects(meshes.filter(m=>m.visible&&!m.material.transparent))[0]?.object||null)});

// Controls
const fans=$('#fan');Object.entries(chassis.options).forEach(([id,o])=>{const l=document.createElement('label'),i=document.createElement('input');i.type='radio';i.name='fan';i.value=id;i.checked=id===variant;i.onchange=()=>{variant=id;remember('variant',id);load()};l.append(i,o.name);fans.append(l)});
all('#panel input[type=checkbox]').forEach(i=>i.onchange=visible);all('[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view));
$('#lift').onclick=e=>{const b=e.currentTarget,up=!lifted();b.setAttribute('aria-pressed',up);b.textContent=up?'Lower the cartridge':'Lift out the cartridge';visible();raise()};
addEventListener('keydown',e=>{if(e.key==='Escape'&&selected)select(null)});

// Drawing sheets: scroll position is the pan, image width is the zoom
const paper=$('#sheet'),image=paper.querySelector('img'),sheets=$('#sheets');let zoom=narrow.matches?2.4:1; // a whole sheet is unreadable at phone width
chassis.sheets.forEach(p=>sheets.add(new Option(p.page+'. '+p.title,p.page)));
function fitWidth(){const w=paper.clientWidth-24,h=paper.clientHeight-24;return narrow.matches?w:Math.min(w,h*chassis.sheetRatio)}
function scale(next,x=paper.clientWidth/2,y=paper.clientHeight/2){
 next=Math.min(8,Math.max(1,next));const old=image.getBoundingClientRect(),frame=paper.getBoundingClientRect(),u=old.width?(frame.left+x-old.left)/old.width:.5,v=old.height?(frame.top+y-old.top)/old.height:.5;
 zoom=next;image.style.width=fitWidth()*zoom+'px';image.style.aspectRatio=chassis.sheetRatio;
 const now=image.getBoundingClientRect();paper.scrollLeft+=now.left+u*now.width-frame.left-x;paper.scrollTop+=now.top+v*now.height-frame.top-y;$('#zoomOut').disabled=zoom===1;
}
function showSheet(n){
 sheets.value=n;const src='../drawings/'+chassis.family+'-'+n+'.svg?rev='+chassis.drawingRevision;$('#sheetDownload').href=src;image.alt=sheets.selectedOptions[0].text;
 $('#previous').disabled=+n===1;$('#next').disabled=+n===chassis.sheets.length;if(page.dataset.mode!=='model'){image.src=src;remember('sheet',n)}
}
sheets.onchange=()=>showSheet(sheets.value);$('#previous').onclick=()=>showSheet(+sheets.value-1);$('#next').onclick=()=>showSheet(+sheets.value+1);
$('#zoomIn').onclick=()=>scale(zoom*1.5);$('#zoomOut').onclick=()=>scale(zoom/1.5);$('#fit').onclick=()=>scale(1);
paper.addEventListener('wheel',e=>{e.preventDefault();const f=paper.getBoundingClientRect();scale(zoom*Math.exp(-Math.max(-60,Math.min(60,e.deltaY))*.004),e.clientX-f.left,e.clientY-f.top)},{passive:false});
paper.addEventListener('dblclick',e=>{const f=paper.getBoundingClientRect();scale(zoom*2,e.clientX-f.left,e.clientY-f.top)});
paper.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button)return;paper.setPointerCapture(e.pointerId);paper.classList.add('drag')});
paper.addEventListener('pointermove',e=>{if(paper.classList.contains('drag')){paper.scrollLeft-=e.movementX;paper.scrollTop-=e.movementY}});
for(const end of ['pointerup','pointercancel'])paper.addEventListener(end,()=>paper.classList.remove('drag'));
new ResizeObserver(()=>{if(paper.clientWidth)scale(zoom)}).observe(paper);

// Layout: model, drawings, or both on a wide screen
function layout(mode){
 if(mode==='both'&&!wide.matches)mode='drawings';page.dataset.mode=mode;all('[data-layout]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.layout===mode));
 remember('view',mode==='model'?null:mode);if(mode==='model')remember('sheet',null);showSheet(sheets.value);
}
all('[data-layout]').forEach(b=>b.onclick=()=>layout(b.dataset.layout));wide.addEventListener('change',()=>{if(page.dataset.mode==='both')layout('model')});
const firstSheet=chassis.sheets.some(p=>p.page===+params.get('sheet'))?params.get('sheet'):1;sheets.value=firstSheet;
layout(['drawings','both'].includes(params.get('view'))?params.get('view'):params.get('sheet')?'drawings':'model');load();
