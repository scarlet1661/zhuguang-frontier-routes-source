// Same GLB as Unreal. No network, player profile or game process.
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict'),crypto=require('crypto')
const {chromium}=require(process.env.ZG_PLAYWRIGHT||'playwright')
const base=path.resolve(__dirname,'../..'),out=path.resolve(base,'Automation/Evidence/K01FirstHaul')
const study=process.argv.includes("--stand"),reference=process.argv.includes("--prior"),pair=study||reference
const meta=JSON.parse(fs.readFileSync(path.join(out,study?'bench59-study.json':reference?'wall-fitted.json':process.argv.includes('--preview')?'wall-study.json':'wall-service.json'),'utf8'))
const data=fs.readFileSync(path.join(out,meta.key,'wall.glb'))
assert.equal(crypto.createHash('sha256').update(data).digest('hex'),meta.glb)
function realSurfaces(){
  const helm=path.resolve(out,'../K01HelmIntegration/native-r34')
  const table=JSON.parse(fs.readFileSync(path.join(helm,'isolated-surfaces.json'),'utf8'))
  const sheet=JSON.parse(fs.readFileSync(path.join(out,'wall-fitted.json'),'utf8'))
  const slots=JSON.parse(fs.readFileSync(path.join(out,sheet.key,'receipt.json'),'utf8')).materials
  const surfaces={}
  for(const [name,full] of Object.entries(slots)){
    if(name==='afterhouse_lamp')continue
    const finish=full.split('.').at(-1).replace(/^MI_/,'M_')
    const set=table[finish]
    assert(set&&set.Color&&set.Normal&&set.ORM,finish)
    surfaces[name]=Object.fromEntries(Object.entries(set).map(([key,fn])=>{
      assert(/^T_Cabin[A-Za-z]+_[a-f0-9]+\.png$/.test(fn))
      return [key,"data:image/png;base64,"+fs.readFileSync(path.join(helm,'textures',fn)).toString('base64')]
    }))
  }
  return surfaces
}
async function main(){
 const browser=await chromium.launch({headless:true,executablePath:path.join(process.env['ProgramFiles(x86)'],'Microsoft/Edge/Application/msedge.exe'),
 args:['--no-first-run','--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-extensions','--no-proxy-server','--disable-component-update','--use-angle=swiftshader','--enable-unsafe-swiftshader']})
 try{
   const width=pair?1920:1600,height=pair?1080:960
   const page=await browser.newPage({viewport:{width,height},acceptDownloads:false,offline:true})
   page.on('pageerror',e=>console.error(e.message))
   await page.setContent('<style>*{margin:0}</style><canvas></canvas>')
   await page.addScriptTag({path:path.join(base,'Builds/美术台/three.js')})
   if(pair)await page.evaluate(s=>window.stock=s,realSurfaces())
   const n=await page.evaluate(async bytes=>{
    const url=s=>URL.createObjectURL(new Blob([s],{type:'text/javascript'})),raw=window.modules
    const core=url(raw.core),engine=url(raw.three.replaceAll('./three.core.min.js',core))
    const fix=s=>s.replace(/from\s+['"]three['"]/g,"from '"+engine+"'")
    const util=url(fix(raw.geom)),model=url(fix(raw.gltf).replaceAll('../utils/BufferGeometryUtils.js',util))
    const T=await import(engine),{GLTFLoader}=await import(model)
    const doc=await new GLTFLoader().parseAsync(Uint8Array.from(atob(bytes),c=>c.charCodeAt(0)).buffer,'')
    if(window.stock){
      const loader=new T.TextureLoader(),materials=new Map()
      doc.scene.traverse(m=>{if(m.isMesh&&m.material.name!=='afterhouse_lamp')materials.set(m.material.name,m.material)})
      await Promise.all([...materials].map(async([name,m])=>{
        const src=window.stock[name]
        if(!src)throw Error('No R34 material: '+name)
        const [base,orm,norm]=await Promise.all([src.Color,src.ORM,src.Normal].map(async s=>{
          const x=await loader.loadAsync(s);x.flipY=false;x.wrapS=x.wrapT=T.RepeatWrapping;return x
        }))
        base.colorSpace=T.SRGBColorSpace
        m.map=base;m.color.setRGB(1,1,1)
        m.normalMap=norm;m.normalScale.set(1,-1)
        m.roughness=m.metalness=1;m.metalnessMap=m.roughnessMap=m.aoMap=orm
        m.needsUpdate=true
      }))
    }
    const scene=new T.Scene(),cam=new T.PerspectiveCamera(56,innerWidth/innerHeight,.01,12)
    const render=new T.WebGLRenderer({canvas:document.querySelector('canvas'),antialias:true,preserveDrawingBuffer:true})
    render.setSize(innerWidth,innerHeight)
    render.outputColorSpace=T.SRGBColorSpace
    render.toneMapping=T.ACESFilmicToneMapping
    render.toneMappingExposure=1.07
    render.shadowMap.enabled=true
    render.shadowMap.type=T.PCFSoftShadowMap
    scene.background=new T.Color(0x141e24)
    const studio=new T.Scene()
    studio.background=new T.Color(0x9faeb4)
    for(const [x,y,z,w,h,d,k]of [[0,3,0,2,.1,7,3],[2,1,0,.1,5,1.6,1.9],[-2,1,0,.1,5,6,.06],[0,1,3,1.2,2,.1,2.2],[0,1,-3,.6,4,.1,1.1]]){
      const m=new T.Mesh(new T.BoxGeometry(w,h,d),new T.MeshBasicMaterial({color:new T.Color(k,k*.952,k*.89)}))
      m.position.set(x,y,z);studio.add(m)
    }
    const pm=new T.PMREMGenerator(render)
    scene.environment=pm.fromScene(studio,.04,.1,10).texture
    scene.environmentIntensity=.46
    const point=(x,y,z)=>new T.Vector3(x*.01,z*.01,y*.01)
    const gray=new T.MeshStandardMaterial({color:0x939a9b,metalness:0,roughness:.65})
    let t=0
    doc.scene.traverse(m=>{if(!m.isMesh)return
      m.castShadow=m.receiveShadow=true;m.userData.base=m.material;t+=m.geometry.index.count/3
      if(m.material.name==='afterhouse_lamp')m.material.emissiveIntensity=3.8})
    scene.add(doc.scene)
    function lamp(p,q,power,color,angle){
      const s=new T.SpotLight(color,power,4,angle,.76,2)
      s.position.copy(point(...p));s.target.position.copy(point(...q))
      s.castShadow=true;s.shadow.mapSize.setScalar(1536);s.shadow.camera.near=.03;s.shadow.camera.far=4
      s.shadow.bias=-.000016;s.shadow.normalBias=.0013
      scene.add(s,s.target)
    }
    lamp([-835,50,233],[-951,0,102],6.5,0xffefdb,1.05)
    lamp([-806,-141,157],[-952,-90,123],3.,0xbadfff,1.)
    if(window.stock){
      for(const y of [-60,-20,20,60])lamp([-956.,y,176.20],[-945,y,92],.29,0xffeed7,1.27)
      lamp([-826,76,133],[-937,87,69],2.32,0xf3e4c8,1.18)
    }else for(const y of [-54,0,54])lamp([-958,y,176.75],[-946,y,92],.86,0xffedd8,1.14)
    window.renderStation=(pos,target,horizontal,clay=false)=>{
      cam.position.copy(point(...pos));cam.lookAt(point(...target))
      cam.fov=360/Math.PI*Math.atan(Math.tan(horizontal*Math.PI/360)/cam.aspect)
      cam.updateProjectionMatrix()
      doc.scene.traverse(m=>{if(m.isMesh)m.material=clay?gray:m.userData.base})
      render.render(scene,cam)
    }
    return t
   },data.toString('base64'))
   assert.equal(n,Object.values(meta.assets).reduce((s,m)=>s+m.triangles,0))
   const views=pair?[
    ['room',[-712,5,159],[-955,0,125],85],
    ['hand',[-839,-10,154],[-961,-27,139],68],
    ['spares',[-823,74,162],[-950,110,122],64],
    ['clay',[-852,106,161],[-949,35,124],86,true],
    ['cabinet',[-853,23,131],[-943,43,67],88],
    ['turned',[-621,15.5,164],[-955,111.3,109],76]
   ]:[
    ['wall',[-712,5,159],[-955,0,125],85],
    ['vise',[-862,2,152],[-945,-48,119],71],
    ['locker',[-866,62,164],[-950,121,145],65],
    ['stock',[-902,2,162],[-951,44,128],62],
    ['return',[-866,-54,153],[-951,23,126],78,true],
    ['upper',[-865,2,152],[-948,27,202],62]]
   for(const [name,...args]of views){
     await page.evaluate(a=>window.renderStation(...a),args)
     await page.screenshot({path:pair?path.join(out,'lookout',(study?'stand-':'prior-')+name+'.png'):path.join(out,meta.key,name+'.png')})
   }
   console.log(meta.key,n,views.map(x=>x[0]).join(' '))
 }finally{await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1})
