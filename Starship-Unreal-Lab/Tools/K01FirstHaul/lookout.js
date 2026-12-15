'use strict';
(async()=>{
 const $=s=>document.getElementById(s),readout=$('status');
 function issue(e){console.error(e);readout.hidden=false;readout.textContent='装配未完成　'+e.message}
 window.onerror=(_a,_b,_c,_d,e)=>{if(e)issue(e)};
 window.onunhandledrejection=e=>issue(e.reason);
 try {
 const haven=document.body.hasAttribute("data-haven"),src=haven?'outbound.js':'version.js',
       pref=haven?'ZG.QM.viewer':'ZG.YW.viewer',act=haven?'▶　出港':'▶　进近';
 const url=source=>URL.createObjectURL(new Blob([source],{type:'text/javascript'}));
 const raw=window.modules,core=url(raw.core),engine=url(raw.three.replaceAll('./three.core.min.js',core));
 const fix=s=>s.replace(/from\s+['"]three['"]/g,"from '"+engine+"'");
 const util=url(fix(raw.geom)),model=url(fix(raw.gltf).replaceAll('../utils/BufferGeometryUtils.js',util));
 const T=await import(engine),{OrbitControls}=await import(url(fix(raw.orbit))),{GLTFLoader}=await import(model);
 window.modules=null;
 const vec=(...q)=>new T.Vector3(...q),vAt=(row,j)=>vec(...row.slice(j,j+3)),sz=()=>innerWidth/innerHeight;
 const loader=new GLTFLoader(),canvas=$('scene'),render=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'});
 render.setPixelRatio(Math.min(1.65,devicePixelRatio)); render.outputColorSpace=T.SRGBColorSpace;
 render.toneMapping=T.ACESFilmicToneMapping;render.toneMappingExposure=1.12;
 render.shadowMap.enabled=true;render.shadowMap.type=T.PCFSoftShadowMap;
 const area=new T.Scene(),cam=new T.PerspectiveCamera(45,sz(),1,11000);
 const elevations=new T.OrthographicCamera(-140,140,80,-80,.1,11000);
 const controls=new OrbitControls(cam,canvas);
 controls.enableDamping=false;controls.zoomToCursor=true;
 controls.minDistance=.3;controls.maxDistance=7200;controls.screenSpacePanning=true;
 const sky=new T.HemisphereLight(0xcedfee,0x757781,1.13),sun=new T.DirectionalLight(0xffe9cd,3.32);
 area.add(sky,sun,sun.target);
 sun.castShadow=true;sun.shadow.mapSize.set(3072,3072);
 Object.assign(sun.shadow.camera,{top:2075,bottom:-2075,left:-2075,right:2075,near:20,far:9250});
 sun.shadow.normalBias=.19;sun.shadow.bias=-.00013;sun.shadow.camera.updateProjectionMatrix();
 const edge=new T.DirectionalLight(0xb6d9ff,.94);
 edge.position.set(-460,295,750);area.add(edge);
 const bowl=new T.SphereGeometry(6700,44,28);
 const infinity=new T.Mesh(bowl,new T.ShaderMaterial({depthWrite:false,side:T.BackSide,vertexShader:
 'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:'varying vec3 v;void main(){vec3 n=normalize(v);float f=max(0.,.58+n.y*.54-n.x*.33);vec3 c=mix(vec3(.009,.02,.037),vec3(.074,.123,.183),f*f);gl_FragColor=vec4(c,1.);}'}));
 area.add(infinity);
 let next=74333,rand=()=>((next=next*16807%2147483647)/2147483647);
 const stars=Array.from({length:4600},()=>vec(rand()-.5,rand()-.5,rand()-.5).normalize().multiplyScalar(6500));
 const skyDots=new T.Points(new T.BufferGeometry().setFromPoints(stars),new T.PointsMaterial({color:0xb3d8fe,size:1.3,sizeAttenuation:false,opacity:.52,transparent:true,depthWrite:false}));
 area.add(skyDots);
 const helmScene=new T.Scene(),helmCam=new T.PerspectiveCamera(63,sz(),.026,13);
 const lumen=new T.DirectionalLight(0xffefdc,1.1);
 lumen.position.set(-1.3,3,1.7);
 helmScene.add(new T.HemisphereLight(0xe0edff,0x81949f,1.31),lumen);
 const study=new T.MeshStandardMaterial({name:'foundry',color:0xbac3c9,metalness:.04,roughness:.68});
 const docks=[vec(0,1170,856),vec(2520,2871,-3450)],views={freight:[vec(-113.2,2.03,106.6),vec(-101.21,10.112,110.08)],steps:[vec(-99.4,5.09,73),vec(-99.4,.117,59.69)],walk:[vec(-96.,8.91,126),vec(-100.4,10.13,97)],hall:[vec(-96.43,10.42,151.56),vec(-102.22,10.13,134.58)],landing:[vec(-104.67,9.46,140.4),vec(-102.45,10.14,137.74)],scale:[vec(-68.5,-.41,0),vec(-76.6,2.,6.7)],plan:[vec(0,0,48),vec(41,324,-143)],axis:[vec(),vec()],register:[vec(0,6,-50),vec(0,6,-279)],orbit:docks,back:[vec(0,1200,856),vec(-2250,1270,5820)],jetty:[vec(-3,0,6),vec(-147,51,-275)]};
 let route,station,chair,rig,doors,feed,loading=false,paint=true,oblique=false,ready=false,view='orbit',running=false,playRate=1;
 let dirty=true,elapsed=2.62,timeout=0,packets={},files={},stopped=false,limit=0;
 // Select only the nearby room sources, with the same photometric points,
 // colours and ranges as the executable. No ambient wash from the open sky.
 const sources=Array.from({length:10},(_,i)=>{
   const spot=new T.SpotLight(0xffffff,0,14,Math.PI*.339,.54,2);
   if(i<2){
     spot.castShadow=true;spot.shadow.mapSize.set(1024,1024);
     spot.shadow.normalBias=.006;spot.shadow.bias=-.00018;
     spot.shadow.camera.near=.12;
   }
   area.add(spot,spot.target);
   return spot;
 });
 function worklights(active){
   const at=route.targets[0],r=vec(...at);
   const aim=cam.position.clone().lerp(controls.target,.54);
   const cards=active?(receiving()?[
        [[27.5,4.29,0],[27.5,-1.63,0],[224.,8.2,0]],
        [[23.09,2.93,0],[17.5,-1.63,0],[318.,10.85,1]],
        [[18.12,4.76,-3.94],[17.4,-1.63,-1.9],[370,11.5,0]],
        [[18.12,4.76,3.94],[17.4,-1.63,1.9],[370,11.5,0]]]:route.spots):[];
   const near=cards.map(([a,b,c])=>{
     const A=vec(...a).add(r),B=vec(...b).add(r);
     return {A,B,c,d:Math.min(B.distanceTo(aim),B.distanceTo(cam.position)*1.34)/Math.sqrt(c[1])};
   }).sort((a,b)=>a.d-b.d);
   sources.forEach((l,i)=>{
     const n=near[i];if(!n){l.intensity=0;return}
     const [cd,rad,warm]=n.c;
     l.position.copy(n.A);l.target.position.copy(n.B);
     l.intensity=cd*.242;l.distance=rad;l.color.setRGB(...(warm?[1,.793,.514]:[.701,.899,1]));
   });
   sun.intensity=active?.035:3.32;edge.intensity=active?.08:.94;
 }
 const lamp=new T.DirectionalLight(0xfff2d6,2.7);
 lamp.position.set(-85,320,-121);lamp.visible=false;area.add(lamp);
 const section=[new T.Plane(vec(0,-1,0),11.8),new T.Plane(vec(0,1,0),4.2),
     new T.Plane(vec(0,0,-1),160.1),new T.Plane(vec(0,0,1),78.1),new T.Plane(vec(-1,0,0),132.),new T.Plane(vec(1,0,0),132.)];
 const havenRooms={"turnhall":"机库人行侧","lock":"气闸内侧","pier":"换班厅","office":"值班台","staff":"交还口","stair":"上层步道","bridge":"层间休息段","orient":"转角","corner":"观景廊","observe":"转角候船厅","window":"上层窗带","pierback":"返回机库","cargoeye":"换班厅看货运线","cargoqueue":"返船口候船席"};
 const publicView=()=>haven ? view in havenRooms : ['steps','walk','hall','landing','freight'].includes(view);
 // Inspection seats in the same station frame. The saved azimuth and
 // dolly continue to take precedence over defaults during hot reload.
 const detailNames={jamb:'闸口',spring:'环梁',limb:'转运臂',hub:'轴座',glass:'观测镜',shade:'遮光面',aftbay:'背港',trunk:'冷却干线',wing:'散热翼',service:'联接桁架'};
 const C=vec(0,1110.17,803.20),N=vec(0,.506,-.86253),U=vec(1,0,0),V=vec(0,.86253,.506);
 const pt=(r,v,n)=>C.clone().addScaledVector(U,r).addScaledVector(V,v).addScaledVector(N,n);
 Object.assign(views,{
  jamb:[vec(-88,6,-50),vec(-107,13.5,-88.5)],
  spring:[vec(-75,21,-56),vec(-142,7,-180)],
  limb:[pt(803,0,-64),pt(649,-400,676)],
  hub:[pt(308,0,-13),pt(512,-302,266)],
  glass:[pt(0,0,107),pt(97,114,982)],
  shade:[pt(-250,0,439),pt(-947,-416,395)],
  aftbay:[pt(-1018,588,-175),pt(-942,478,-548)],
  trunk:[pt(0,0,-511),pt(855,704,-925)],
  wing:[pt(-26,410,-578),pt(-335,825,-1245)],
  service:[pt(-428,-660,-35),pt(-1103,-398,431)]
 });
 if(haven){
  for(const name of Object.keys(views)) delete views[name];
  for(const name of Object.keys(detailNames)) delete detailNames[name];
  Object.assign(views,{axis:[vec(),vec()],orbit:[vec(-32,-209,37),vec(992,3255,-4075)],back:[vec(-88,-254,124),vec(-1964,-1986,4770)],turn:[vec(128,1,110),vec(422,191,-179)],spire:[vec(-94,84,245),vec(836,595,-585)],port:[vec(-88,-262,280),vec(-88,613,-4570)],depot:[vec(-76,41,-50),vec(-228,118,-182)],
   jetty:[vec(-88,6,-48),vec(-88,16,-318)],tram:[vec(-79,56,-156),vec(-2,47,-106)],
   rake:[vec(-90,3,-48),vec(92,67,-224)],graving:[vec(-75,56,-116),vec(-470,351,310)],doors:[vec(-38,13,-40),vec(-131,1,-117)],rib:[vec(336,-66,-1170),vec(395,-35,-1074)],bogie:[vec(307,-89,-1158),vec(299,-85,-1165)],tail:[vec(-96,-305,-54),vec(-1607,3024,3203)]});
  Object.assign(views,{turnhall:[vec(-11.32,-0.07,51.47),vec(-11.1,0.02,44.57)],
   lock:[vec(-11.2,0.94,65.74),vec(-11.45,0.09,58.7)],
   pier:[vec(-6,9.74,123.43),vec(-14.62,10.06,127.92)],
   office:[vec(-10.31,10.36,128),vec(-10,10.06,117)],
   // Same standing point and pitch as the shipping camera on the third pane.
   cargoeye:[vec(1.25168,10.0715-20*Math.tan(Math.PI/30),90.6264),vec(1.25168,10.0715,110.6264)],cargoqueue:[vec(-2.32,9.70,110.81),vec(-6.8,10.04,119.2)],
   staff:[vec(.65,9.69,130.45),vec(-.37,10.06,125.58)],
   stair:[vec(39,12.8,121),vec(31.4,10.06,121)],
   bridge:[vec(68,17.1,121),vec(56.8,17.5,121)],
   orient:[vec(121.6,24.76,117.76),vec(113,24.99,121)],
   corner:[vec(149.32,24.92,88.62),vec(141.22,24.99,96.94)],
   observe:[vec(149.12,24.68,82.95),vec(137.24,24.99,75.23)],
   window:[vec(165.23,25.14,72.33),vec(157.79,24.99,79.08)],
   pierback:[vec(-6,9.71,122.531),vec(5.8,10.06,122.13)]});
  Object.assign(detailNames,havenRooms);
  Object.assign(detailNames,{port:'舷外全港',turn:'转角候船层',spire:'转运层',depot:'换乘厅',rib:'舷外作业车',bogie:'车脚与防脱槽',rake:'斜看泊区',graving:'机库上层',doors:'回望门梁',tail:'上甲板'});
  sun.shadow.camera.left=sun.shadow.camera.bottom=-1800;
  sun.shadow.camera.top=sun.shadow.camera.right=1800;
  sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.085;sun.shadow.bias=-.000044;
  elapsed=4.4;
 }
 for(const [key,text] of Object.entries(detailNames))$('detail').add(new Option(text,key));
 const receiving=()=>view==='scale'||view==='smallload';
 views.smallload=views.scale;
 const orbit=()=>views[view]!==undefined;
 const adjust=(q)=>{cam.up.set(0,1,0);controls.target.copy(q[0]);cam.position.copy(q[1]);cam.lookAt(q[0]);controls.update()};
 function lens(){
  const f=2*T.MathUtils.radToDeg(Math.atan(Math.tan(48*Math.PI/180)/sz()));
  cam.fov=orbit()? (haven&&view==='cargoeye'?2*T.MathUtils.radToDeg(Math.atan(Math.tan(38*Math.PI/180)/sz())):publicView()?59:receiving()?48:view==='jetty'?44:40):f;cam.aspect=sz();
  cam.near=orbit()?.12:.32;cam.far=11000;cam.updateProjectionMatrix();
  const hw=view==='axis'?Math.max(1650,1690*sz()):Math.max(140,45*sz());
  Object.assign(elevations,{left:-hw,right:hw,top:hw/sz(),bottom:-hw/sz()});
  elevations.updateProjectionMatrix();
  helmCam.fov=f;helmCam.aspect=sz();helmCam.updateProjectionMatrix();
 }
 function position(name,keep){
  view=name;$('detail').value=name in detailNames?name:'';if(receiving()&&!keep)elapsed=.2;limit=publicView()&&!haven?256:receiving()?5:route?.tape.at(-1)[0]||limit;$('scrub').max=limit;if(elapsed>limit)elapsed=2.62;if(!running)$('play').textContent=(publicView()||receiving())?'▶　运转' :act;controls.enabled=orbit()&&name!=='register'&&name!=='axis';lens();if(orbit()&&!keep)adjust(views[view]);
  for(const b of document.querySelectorAll('[data-c]'))b.setAttribute('aria-pressed',String(b.dataset.c===view));
  $('hints').textContent=orbit()?'左键旋转　滚轮缩放　右键平移　H 隐藏界面':'实测轨迹　水平视场 96°　空格播放　H 隐藏界面';
  dirty=true;
 }
 function material(){
  if(!station)return;
  station.traverse(n=>{if(n.isMesh)n.material=paint?n.userData.tint:study});
  if(chair)chair.traverse(n=>{if(n.isMesh)n.material=paint?n.userData.tint:study});
  skyDots.visible=paint;infinity.visible=paint;
  render.setClearColor(paint?0x070e15:0x202831,1);
  $('paint').setAttribute('aria-pressed',String(paint));$('clay').setAttribute('aria-pressed',String(!paint));dirty=true;
 }
 function illumination(){ $('sun').textContent=oblique?'掠射光':'同光位';$('sun').setAttribute('aria-pressed',String(oblique));dirty=true; }
 function state(){
  if(!ready)return;const v={view,paint,elapsed,oblique,camera:cam.position.toArray(),target:controls.target.toArray(),playRate};
  try{localStorage.setItem(pref,JSON.stringify(v))}catch{}
 }
 function last(){
  let z={};try{z=JSON.parse(localStorage.getItem(pref)||'{}')}catch{}
  if(z.view&&[...Object.keys(views),'seat','front'].includes(z.view)){
   paint=z.paint;elapsed=z.elapsed;oblique=z.oblique;playRate=z.playRate;
   $('speed').textContent=playRate+'×';position(z.view,true);
   if(orbit())adjust([vec(...z.target),vec(...z.camera)]);
  }else position('orbit',false);
 }
 function blend(track,t){
  let low=0,high=track.length-1;
  while(high-low>1){const mid=(low+high)>>1;if(track[mid][0]>t)high=mid;else low=mid}
  const a=track[low],b=track[high],k=T.MathUtils.clamp((t-a[0])/(b[0]-a[0]||1),0,1);
  return a.map((v,i)=>v+(b[i]-v)*k)
 }

 // The flight and berth panels use R34's active-matrix surfaces and UV0.
 // This stand reads flight telemetry, never the player's navigation state.
 const screens=[];let avionicsFrame=-1;
 function bindScreens(root){
   screens.splice(0);avionicsFrame=-1;
   root.traverse(n=>{
    if(!n.isMesh)return;
    const channel=/^SM_Screen_(flight|nav|berth|systems)/.exec(n.name)?.[1];if(!channel)return;
    const glass=document.createElement('canvas');
    glass.width=channel==='flight'?1080:channel==='berth'?420:720;glass.height=520;
    const tex=new T.CanvasTexture(glass);
    tex.flipY=false;tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=4;
    n.userData.tint.dispose();n.userData.tint=n.material=new T.MeshBasicMaterial({map:tex,toneMapped:false});
    screens.push({kind:channel,w:glass.width,h:glass.height,tex,c:glass.getContext('2d')})
   })
 }
 function avionics(row){
   const frame=Math.round(10*row[0]);if(frame===avionicsFrame)return;avionicsFrame=frame;
   const dist=row[14],v=row[15],near=dist<140;
   for(const {kind,w,h,c,tex} of screens){
    const ice='#91ece7',fog='#72999f',paper='#eef7fa',amber='#f4b260',cyan='#63d0d2';
    const line=(x,y,a,b,col='#29505a',s=2)=>{c.strokeStyle=col;c.lineWidth=s;c.beginPath();c.moveTo(x,y);c.lineTo(a,b);c.stroke()};
    const text=(x,y,s,f,col=paper,anchor='left')=>{c.fillStyle=col;c.font='500 '+f+'px "Microsoft YaHei",monospace';c.textAlign=anchor;c.fillText(s,x,y)};
    c.fillStyle='#041217';c.fillRect(0,0,w,h);c.fillStyle='#0b2028';c.fillRect(0,0,w,58);line(0,58,w,58);
    const main=kind==='flight';
    text(21,40,main?(haven?'启明港　/　出港':'远望站　/　进近'):kind==='berth'?'泊位引导':kind==='nav'?'航线':'航行状态',27,paper);
    text(w-24,40,main?Math.round(dist)+' m':'01',27,ice,'right');
    if(main){
     const px=509,py=260;
     c.fillStyle='#143c4a';c.fillRect(271,79,476,py-79);
     c.fillStyle='#142327';c.fillRect(271,py,476,155);
     for(let i=-4;i<=4;i++){
      const b=py+i*38,l=(i%2?42:84);
      line(px-l,b,px+l,b,fog,i===0?2:1);
      if(i!==0&&i%2===0)text(px+l+9,b+6,(-i*5).toString(),17,fog);
     }
     line(276,py,434,py,ice);line(584,py,745,py,ice);
     line(px-64,py,px-19,py,amber,5);line(px+18,py,px+64,py,amber,5);line(px-19,py,px,py+15,amber,5);line(px+18,py,px,py+15,amber,5);
     text(28,111,'地速',24,fog);text(28,215,v.toFixed(1),65);text(29,255,'m/s',22,ice);
     text(803,111,'分配泊位',24,fog);text(803,213,'01',61);text(806,254,haven?'离泊':near?'对正':'靠港',22,ice);
     for(let j=0;j<29;j++){
      const x=31+j*6.8;line(x,297,x,318,j<29*Math.min(1,v/180)?cyan:'#24444f',4)
     }
     line(26,444,w-27,444);text(25,490,haven?'K–01  /  离港轨迹':'K–01  /  进港轨迹',23,ice);text(w-31,490,'01   02   03',24,fog,'right');
    }else if(kind==='berth'){
     text(27,113,'距泊位',24,fog);text(27,181,Math.round(dist)+' m',49);
     text(27,241,'相对速度',24,fog);text(27,290,v.toFixed(1)+' m/s',37,ice);
     for(let i=0;i<3;i++){line(29,341+i*45,173,341+i*45,fog);text(205,354+i*45,'0'+(i+1),24,i===0?amber:fog)}
    }else{
     c.strokeStyle=cyan;
     for(let k=1;k<=3;k++){c.beginPath();c.ellipse(w*.46,269,k*65,k*54,-.46,0,Math.PI*2);c.stroke()}
     line(w*.46,269,w*.7,131,amber,3);text(30,474,v.toFixed(1)+' m/s',26);
    }
    tex.needsUpdate=true;
   }
 }

 function pose(t){
  const row=blend(route.tape,t),check=view==='register',progress=t/limit;
  const checkOpen=progress*progress*(3-2*progress);
  if(!orbit()){
   cam.position.copy(vAt(row,1));cam.up.copy(vAt(row,7).normalize());
   cam.lookAt(cam.position.clone().add(vAt(row,4).normalize()))
  }
  const direction=oblique?vec(-.76,.03,-.5):vAt(row,10);
  sun.target.position.set(0,1170,850);sun.position.copy(sun.target.position).addScaledVector(direction.normalize(),4100);
  if(haven){
   sun.target.position.set(-88,-250,366);sun.position.copy(sun.target.position).addScaledVector(direction.normalize(),4100);
   const aboard=publicView();
   worklights(aboard);
   for(const node of doors){
    const a=aboard ? (node.name.startsWith('entry')?0:1) : row[node.name.startsWith('entry')?19:20];
    node.position.x=(node.name.endsWith('L')?-1:1)*route.stroke*a*a*(3-2*a);
   }
   const [stop,axis]=route.rail;
   station.getObjectByName('car').position.fromArray(stop).addScaledVector(vec(...axis),row[13]);
   $('readout').textContent='距泊位 '+Math.round(row[14])+' m  /  '+row[15].toFixed(1)+' m/s';
   $('headline').textContent=orbit()?({...detailNames,jetty:'首泊区',back:'背光侧',orbit:'启明港　/　转运站',tram:'高架车站'})[view]:'启明港　/　出港';
   $('ruler').hidden=view!=='axis';
   $('legend').textContent=aboard?'承压区　·　同源建筑预览':'同源外港　·　不含机库内景';
   if(aboard)$('readout').textContent='站姿　/　静态预览';
   if(view==='axis'){
    const [c,eye]=views.axis;
    elevations.up.copy(vec(1,0,0).cross(eye.clone().sub(c)).normalize());
    elevations.position.copy(eye);elevations.lookAt(c);
    $('readout').textContent='轴向正投影';
    $('headline').textContent='启明港　/　船坞俯视';
    $('legend').textContent='同尺　200 m';$('ruler').style.width=(100*innerHeight/elevations.top)+'px';
   }
   $('clock').textContent=t.toFixed(2)+' s';$('scrub').value=t;
   infinity.position.copy(cam.position);skyDots.position.copy(cam.position);
   return
  }
  for(const node of doors){
   const opening=publicView()&&node.name.startsWith('exit')?1:row[node.name.startsWith('entry')?19:20];
   node.position.x=(node.name.endsWith('L')?-1:1)*route.stroke*(check?(node.name.startsWith('entry')?checkOpen:0):opening*opening*(3-2*opening))
  }
  const time=Math.max(0,row[13]*10);
  route.trains.forEach((line,i)=>{
   const tool=station.getObjectByName('lift_'+i),r=blend(line,t%256);
   tool.position.set(r[1],r[2],r[3]);tool.scale.y=r[4];
  });
  for(let k=0;k<2;k++){
    const values=route.anim[k],i=Math.min(values.length-2,Math.floor(time)),a=values[i],b=values[i+1];
   const [d,y,z,open,winch]=a.map((x,j)=>x+(b[j]-x)*Math.min(1,time-i));
   for(const n of rig[k]){
    const j=n.userData.drive;n.visible=true;
    if(j==='left'||j==='right')n.position.set((j==='left'?-1:1)*route.stroke*(check?checkOpen:open),0,0);
    else if(check){n.visible=false;continue}
    else if(j==='hoist')n.position.set(0,15.6,30-26*winch);
    else n.position.set(y,z,-d)
   }
  }
  const slice=view==='plan';
  const inside=publicView();
   for(const h of [-1,1])station.getObjectByName(h<0?'lockL':'lockR').position.x=inside?h*.99:0;
   station.getObjectByName('fence').visible=inside||slice;
   station.getObjectByName('boundsDeck').visible=receiving()||inside;
  station.getObjectByName('splitDoor').position.y=receiving()?5.5:0;
  station.getObjectByName('balance').visible=true;
  const loadIndex=Number(view==='smallload'), step=route.shipment[loadIndex][Math.min(Math.round(60*t),300)];
  for(let k=0;k<2;k++){
    const d=k?-1:1,pack=station.getObjectByName('consignment'+k);
    pack.visible=receiving()&&step[1+k]>0;
    if(pack.visible){pack.position.set(step[1+k],-1.315,-d*1.85);pack.rotation.y=d*Math.PI/2}
    const units=receiving()?step[3+k]:0;
    for(let u=0;u<=8;u++)station.getObjectByName('scale'+k+'_'+u).visible=u===units;
  }
  station.getObjectByName('cutawayOnly').visible=slice;
  render.clippingPlanes=slice?section:[];
  lamp.visible=slice;
  worklights(inside||receiving());
  sky.intensity=inside||receiving()?.908:slice?2.37:1.02;
  const focus=orbit()?cam.position.distanceTo(controls.target):row[14];
  const size=(check?2*elevations.top:2*Math.max(3,focus)*Math.tan(cam.fov*Math.PI/360))*100/innerHeight;
  const width=Math.pow(10,Math.floor(Math.log10(size)));
  const mark=(size/width>5?5:size/width>2?2:1)*width;
  $('ruler').style.width=100*mark/size+'px';
  $('legend').textContent='中心景深参考　'+Number(mark.toPrecision(2))+' m';
  $('readout').textContent=Math.round(row[14]).toLocaleString('en-US')+' m  /  '+Math.round(row[15])+' m/s';
  $('headline').textContent=orbit()?({...detailNames,freight:'连桥　/　下层区间车',steps:'客梯　/　上行',walk:'连桥　/　货运层上方',hall:'远望站　/　转运厅',landing:'转运厅　/　候船席',scale:'收货台　/　第一托',smallload:'收货台　/　第二托',plan:'库后剖视　/　空间预留',axis:'观测轴　/　正投影',register:'门组校核　/　同开度',jetty:'货运脊　/　三座泊区',back:'观测背架',orbit:'深空观测港'})[view]:row[14]>850?'远望站　/　进近':row[14]>95?'泊位 01　/　减速':'泊位 01　/　调头入库';
  if(check){
    $('readout').textContent='正投影  /  单扇位移 '+(route.stroke*checkOpen).toFixed(1)+' m';
    $('hints').textContent='正投影　拖动滑块调整三座舱门　已隐藏作业船与吊车';
    elevations.up.set(0,1,0);elevations.position.copy(views.register[1]);elevations.lookAt(views.register[0]);
  }else if(inside){
     $('readout').textContent='机库　/　客梯　/　连桥　/　转运厅';
     $('hints').textContent='人眼高度 1.68 m　装配预览 · 库内舱门开启';
   }else if(receiving()){
    $('readout').textContent='台面 '+step[3+loadIndex]+' U　/　'+(step[1+loadIndex]===29.5?'已到库位':step[3+loadIndex]?'承接':'送入库位');
    $('hints').textContent='装卸逻辑采样　从落座开始　未显示搬运车';
  }else if(slice){
    $('readout').textContent='人员上层　/　货物下层';
    $('hints').textContent='库内为净空示意　楼梯、天桥与货运轨道采用建筑剖切';
  }else if(view==='axis'){
    const [c,eye]=views.axis;
    elevations.up.copy(vec(1,0,0).cross(eye.clone().sub(c)).normalize());
    elevations.position.copy(eye);elevations.lookAt(c);
    $('readout').textContent='沿主轴正投影　/　正视站环';
    $('hints').textContent='切至整站可绕行查看';
  }
  $('clock').textContent=check?Math.round(100*checkOpen)+' %':t.toFixed(2)+' s';$('scrub').value=t;
  infinity.position.copy(cam.position);skyDots.position.copy(cam.position);
 }
 function animate(go){
  if(go&&(elapsed>=limit-.03||(orbit()&&!publicView()&&!receiving())))elapsed=0;
  if(go&&orbit()&&!publicView()&&!receiving())position('seat',false);
  running=go;$('play').textContent=go?'Ⅱ　暂停':((publicView()||receiving())?'▶　运转' :act);dirty=true;
 }
 let before=performance.now();
 function draw(now){
  if(ready&&(dirty||running)){
   if(running){
    elapsed+=Math.max(0,Math.min(.125,(now-before)*.001))*playRate;
    if(elapsed>=limit){elapsed=limit;animate(false);state()}
   }
   pose(elapsed);
   // Reserve depth precision for centimetre gaps even at kilometre range.
   // At orbit distance DPR and the back wall used to fight by half a metre.
   const from=orbit()?cam.position.distanceTo(controls.target):Math.max(0,cam.position.distanceTo(vAt(route.targets[0],0))-63);
   const near=Math.max(.092,Math.min(35,from*.015));
   if(Math.abs(cam.near-near)>.007){cam.near=near;cam.updateProjectionMatrix()}
   render.autoClear=true;render.render(area,(view==='register'||view==='axis')?elevations:cam);
   if(view==='seat'&&chair){
    if(paint)avionics(blend(route.tape,elapsed));
    render.autoClear=false;render.clearDepth();render.render(helmScene,helmCam)
   }
   canvas.dataset.render=feed.assembly;canvas.dataset.view=view;canvas.dataset.paint=paint?'material':'clay';
   dirty=false;
  }
  before=now;requestAnimationFrame(draw)
 }
 function resize(){render.setSize(innerWidth,innerHeight,false);lens();dirty=true}
 controls.addEventListener('change',()=>{dirty=true;clearTimeout(timeout);timeout=setTimeout(state,150)});
 document.querySelectorAll('[data-c]').forEach(b=>b.onclick=()=>{animate(false);position(b.dataset.c,false);state()});
 $('detail').onchange=e=>{if(e.target.value){animate(false);position(e.target.value,false);state()}};
 $('reset').onclick=()=>{animate(false);elapsed=haven?4.4:2.62;position(view,false);state()};
 $('sun').onclick=()=>{oblique=!oblique;illumination();state()};
 $('paint').onclick=()=>{paint=true;material();state()};
 $('clay').onclick=()=>{paint=false;material();state()};
 $('scrub').oninput=e=>{animate(false);elapsed=Number(e.target.value);dirty=true;state()};
 $('speed').onclick=()=>{playRate=playRate===1?.5:playRate===.5?.25:1;$('speed').textContent=playRate+'×';state()};
 $('play').onclick=()=>{animate(!running);state()};
 window.addEventListener('keydown',e=>{if(e.code==='KeyH')document.body.classList.toggle('clr');
  if(e.code==='Space'&&e.target.tagName!=='BUTTON'){e.preventDefault();animate(!running);state()}});
 window.addEventListener('resize',resize);
 window.addEventListener('pagehide',state);

 function script(file){
  return new Promise((resolve,reject)=>{
   const s=document.createElement('script');s.src=file;
   s.onload=()=>{s.remove();resolve()};s.onerror=()=>{s.remove();reject(new Error('本地文件缺失　'+file))};document.head.append(s)
  })
 }
 window.putAsset=(key,stamp,encoded)=>{packets[key]={stamp,encoded}};
 async function unpack(key,d){
  if(files[key]?.stamp===d.digest)return files[key].obj;
  await script(d.file);
  const slot=haven?({station:'haven',route:'outbound'})[key]||key:key;const p=packets[slot];delete packets[slot];
  if(!p||p.stamp!==d.digest)throw Error('装配版本不符');
  const raw=Uint8Array.from(atob(p.encoded),v=>v.charCodeAt(0));
  const buf=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer();
  if(buf.byteLength!==d.bytes)throw Error('数据长度不符 '+key);
  const h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf)),v=>v.toString(16).padStart(2,'0')).join('');
  if(h!==d.digest)throw Error('文件校验失败 '+key);
  const obj=key==='route'?JSON.parse(new TextDecoder().decode(buf)):(await loader.parseAsync(buf,'')).scene;
  files[key]={stamp:d.digest,obj};return obj
 }
 function release(parent,old){
   if(!old)return;
   parent.remove(old);const freed=new Set();
   old.traverse(n=>{if(n.isMesh){n.geometry.dispose();n.userData.tint?.map?.dispose();freed.add(n.userData.tint)}});freed.forEach(m=>m.dispose())
 }
 function place(parent,node){
  parent.add(node);node.traverse(n=>{if(n.isMesh){n.userData.tint=n.material;n.castShadow=n.receiveShadow=parent===area;n.frustumCulled=true}})
 }
 window.onEdition=async d=>{
  if(loading||feed?.assembly===d.assembly)return;
  if(feed && feed.controller!==d.controller){state();location.reload();return}
  loading=true;
  try {
   const [station2,pilot,track]=await Promise.all(['station','pilot','route'].map(k=>unpack(k,d[k])));
   if(station2!==station){
    if(haven){
     if(!station2.getObjectByName('car')||!track.rail||track.tape.some(row=>row.length!==21))throw Error('高架与实测记录不匹配');
     doors=["entryL","entryR","exitL","exitR"].map(k=>station2.getObjectByName(k));
     if(!doors.every(Boolean)||!Number.isFinite(track.stroke))throw Error("缺少启明港实装门扇");
     release(area,station);station=station2;place(area,station)
    }else{
    const links=[[],[]];
    station2.traverse(n=>{if(n.userData.drive)links[n.userData.lane].push(n)});
    if(links.some(a=>a.length!==4))throw Error('活动件未全部绑定');
    const gates=['entryL','entryR','exitL','exitR'].map(k=>station2.getObjectByName(k));
    if(!gates.every(Boolean)||track.tape.some(row=>row.length!==21))throw Error('主泊位闸门与实测记录不匹配');
    const surfaces=node=>{const out=[];node.traverse(p=>{if(p.isMesh)out.push(p.geometry)});return out};
    for(const lane of links)for(const leaf of lane){
     const key=leaf.userData.drive;
     if(key!=='left'&&key!=='right')continue;
     const original=surfaces(gates[Number(key==='right')]),other=surfaces(leaf);
     if(!original.length||original.length!==other.length||original.some((v,i)=>v!==other[i]))
      throw Error('泊位间未复用同一扇门');
    }
    doors=gates;
    release(area,station);station=station2;rig=links;place(area,station);
    }
   }
   if(chair!==pilot){
    release(helmScene,chair);chair=pilot;place(helmScene,chair);
    bindScreens(chair);
    helmCam.position.set(7.25,1.87,0);helmCam.up.set(0,1,0);
    helmCam.lookAt(8.25,1.87-Math.tan(8*Math.PI/180),0)
   }
   route=track;feed=d;
   if(track.axis){const [centre,normal]=track.axis;
   views.axis[0].fromArray(centre);if(haven)views.axis[0].set(188,0,-850);views.axis[1].fromArray(normal).multiplyScalar(4930).add(views.axis[0]);}
   limit=publicView()&&!haven?256:receiving()?5:track.tape.at(-1)[0];$('scrub').max=limit;
   if(!ready)last();
   elapsed=Math.min(limit,elapsed);material();illumination();
   ready=true;dirty=true;readout.hidden=true;
   $('state').textContent='本机装配　'+d.count.toLocaleString('en-US')+' 面　·　'+d.mesh.slice(0,6);
  }catch(e){issue(e)}
  finally{loading=false}
 };
 resize();requestAnimationFrame(draw);await script(src);
 setInterval(()=>{if(!loading&&!document.hidden)script(src+'?t='+Date.now()).catch(issue)},2500)
 }catch(e){issue(e)}
})();
