"""Export both Meadow approaches from the same fixtures as the client."""
from lookout import (HERE,SITE,CACHE,OUT,data,pbr,pos,File,package,write,tag,js,library,SLOTS,lib)
from orbit_verify import compile_dump,cpp,cut,extent
from darkroom import source_set
from flux import body
import io,sys,struct,json,math,numpy as np
def unit(n):return (HERE/n).read_text('utf8')

from seedwalk import growing_parts
def geometry():
    s=body(source_set('crossing160'))
    s=s[:s.index('struct ShipmentArm')]+s[s.index('struct Keel : OrbitPier'):]
    # Keep the same frame definitions as the current assembly, including
    # the cut through the slab for the live production hall.
    first=s.index('struct RangePort : Crown')
    last=s.index('struct GrainLock:Crown',first)
    s=s[:first]+unit('fields.inl')+'\n'+s[last:]
    s+=unit('lookout_dump.inl').split('static void build()')[0]+"""
int main(){
    if(fopen_s(&rows,"scan.bin","wb")!=0)return 1;
    {Metal m;GrainLock a(m);a.block(false);wire("frontage",m);}
    {Metal m;GrainLock a(m);a.block(true);wire("tail",m);}
    {Metal m;RangePort a(m);a.build();wire("house",m);}
    {Metal m;RangePort a(m);a.covers(true,false);wire("plain",m);}
    {Metal m;RangePort a(m);a.covers(false,true);wire("fan",m);}
    number(0);return fclose(rows);
}"""
    stamp=tag(s,cpp())
    form=io.BytesIO(compile_dump(s,seconds=128))
    def u():return struct.unpack('<I',form.read(4))[0]
    nodes={};soups={}
    while n:=u():
        name=form.read(n).decode()
        nodes[name]=parts=[]
        tri=[]
        for k in range(9):
            nv,ni=u(),u()
            v=np.frombuffer(form.read(32*nv),'<f4').reshape(-1,8);idx=np.frombuffer(form.read(4*ni),'<u4')
            if ni:
                assert ni%3==0 and idx.max()<nv and np.isfinite(v).all()
                parts.append((k,v,idx))
                world=v[:,[2,0,1]].astype(float);world[:,0]*=-1.
                tri.append(world[idx].reshape(-1,3,3))
        a=soups[name]=np.concatenate(tri)
        ar=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5
        print(name,len(a),extent(a),int((ar<1e-7).sum()))
    assert not form.read()
    if '--fit' in sys.argv:
        import tempfile
        for name,arr in soups.items():
            for label,mn,mx in [('approach',(48.5,-11,-1.),(3030,11,13.7)),('park',(-48.,-9.,-1.),(48.,9.,10.)),
                ('nursery',(-82.55,-17.51,-1.54),(-63.10,10.55,4.25)),
                ('pass',(-76.51,-167.,-1.54),(-72.49,-17.41,2.18)),
                ('terminal',(-72.6,-167.,-1.54),(27.6,-163.,2.18)),
                ('green', (9.,-175.55,-1.54),(27.7,-154.45,4.22))]:
                xx=arr[cut(arr,mn,mx)]
                if len(xx):raise ValueError(('interference',name,label,len(xx),extent(xx),xx[0].mean(0)))
    return stamp,nodes,soups

def tape():
    rows=[]
    for q in data(OUT/'tests/seed126/samples.json'):
        c=q.get('scene',{})
        if c.get('local')!='meadow' or not q['sit'] or q['outside'] or 'inBay' not in c:continue
        p=np.array(c['inBay'])*.01
        if p[0]>3100:continue
        if q['dock']=='meadow' and rows:break
        f=np.array(c['attitude']);r=np.cross([0.,0.,1.],f)
        r/=np.linalg.norm(r);u=np.cross(f,r);a=np.column_stack([f,r,u])
        eye=p+a@(np.array(c['eye'])*.01)
        rows.append([q['time'],*pos(eye),*pos(a@c['f']),*pos(u),*pos(a@(-np.array(c['incident']))),
            0.,float(np.linalg.norm(p)),q['speed'],*pos(f),float(c['frontGate']),float(c['backGate'])])
    t=np.array(rows);t[:,0]-=t[0,0]
    assert len(t)>70 and np.all(np.diff(t[:,0])>=0.) and np.isfinite(t).all()
    return t.round(7).tolist()


def viewer():
    # A dedicated approach and rig, using the shared pilot, orbital controls,
    # shader, lamps, materials switch and camera-state restoration.
    controller=unit('lookout.js')
    controller=controller.replace("src=haven?'outbound.js':'version.js'","src='grainfeed.js'").replace("pref=haven?'ZG.QM.viewer':'ZG.YW.viewer'","pref='ZG.MS.viewer'")
    controller=controller.replace("const slot=haven?({station:'haven',route:'outbound'})[key]||key:key","const slot=({station:'harvest',route:'approachms'})[key]||key")
    # Share the ten-light preview pool. These are unshadowed wide-angle
    # luminaires, exactly as in houseLamp(). Avoid borrowing the berth lights.
    a=controller.index('   const cards=active?')
    b=controller.index('   const near=cards',a)
    controller=controller[:a]+'   const cards=active?route.spots:[];\n'+controller[b:]
    a=controller.index('   if(i<2){',controller.index(' const sources=Array.from('))
    controller=controller[:a]+controller[controller.index('   area.add(spot,spot.target);',a):]
    a=controller.index('     l.intensity=cd*.242;')
    b=controller.index('   });',a)
    controller=controller[:a]+"""
     const grow=warm===2,run=formula==='fan'||formula==='picked',fit=formula==='fit';
     l.intensity=.242*(grow?(run?57:fit?27:11):cd);l.distance=rad;
     const spectrum=run?[.857,1,.768]:fit?[1,.709,.419]:[.635,.786,1];
     l.color.setRGB(...(grow?spectrum:warm?[1,.793,.514]:[.701,.899,1]));
"""+controller[b:]
    start=controller.index(' const havenRooms=')
    end=controller.index(" for(const [key,text]",start)
    controller=controller[:start]+"""
 const farming=['seeds','pass','plug','lift','span','catwalk','tall','nursery','trolley','raise','scope','canopy','packing','young'];
 const publicView=()=>farming.includes(view),detailNames={plug:'营养槽',lift:'料箱升降机',span:'收菜台',seeds:'更换循环泵',pass:'育苗窗廊',catwalk:'采收连桥',tall:'向阳中庭',nursery:'种植层',trolley:'层间采收',canopy:'种植床侧视',packing:'回运筐',young:'种植床近看',raise:'天顶',scope:'根系试验廊',ridge:'三号温室',below:'冷库',side:'背架与农场'},M=vec(0,39,210);
 for(const k of Object.keys(views))delete views[k];
 Object.assign(views,{
   orbit:[M,vec(1111,912,-1815)],back:[M,vec(-911,910,2461)],
   jetty:[vec(0,28,-15),vec(49,46,-375)],
   side:[M,vec(1480,487,-522)],ridge:[vec(-196,6,-8),vec(-254,35,-126)],
   below:[vec(0,-77,210),vec(-409,-681,-468)],
   plug:[vec(-158.73,-.337,24.34),vec(-159.91,.12,24.34)],
   lift:[vec(-171.97,-.319,2.11),vec(-168.07,.12,2.11)],
   span:[vec(-168.02,.83,1.98),vec(-168.08,.12,9.52)],
   seeds:[vec(-10.63,.05,79.5),vec(-11.4,.12,74.51)],
   pass:[vec(-113,.79,74.61),vec(-97,.12,74.5)],
   catwalk:[vec(-165.36,1.83,-6),vec(-165,.12,46)],
   tall:[vec(-158.,8.31,13),vec(-165.32,.12,29.5)],
   raise:[vec(-165,70,23),vec(-165.6,.12,33)],
   scope:[vec(-85,.27,87),vec(-97,.12,74.5)],
   nursery:[vec(-165,.28,-27),vec(-165,.12,-8.4)],
   canopy:[vec(-158.653,-.531,23.098),vec(-160.081,.12,24.339)],
   young:[vec(-158.106,-.193,24.339),vec(-160.081,.12,24.339)],
   packing:[vec(-170.720,-.620,2.114),vec(-168.070,.12,2.110)],
   trolley:[vec(-169,-.05,-17.7),vec(-165.,.12,-18.)]
 });
 let formula='plain';
 $('recipe').onchange=()=>{formula=$('recipe').value;dirty=true};
 sun.shadow.camera.left=sun.shadow.camera.bottom=-970;
 sun.shadow.camera.top=sun.shadow.camera.right=970;
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.05;sun.shadow.bias=-.00003;
 """+controller[end:]
    start=controller.index('  sun.target.position.set(0,1170')
    end=controller.index(' function ',start)
    controller=controller[:start]+"""
  sun.target.position.copy(M);sun.position.copy(M).addScaledVector(direction.normalize(),3600);
  const running=formula==='fan'||formula==='picked';
  station.getObjectByName('plain').visible=!running;
  station.getObjectByName('fan').visible=running;
  const inside=publicView();
  for(const key of ['wetdeck','lettuce','picking','sealed','running','installing']){
    const item=station.getObjectByName(key);
    if(item)item.visible=inside&&(key==='wetdeck'||key==='lettuce'||(key==='picking'&&formula==='fan')||key===(running?'running':formula==='fit'?'installing':'sealed'))
  }
  if(inside) for(const part of ['lettuce','picking']){
    station.getObjectByName(part).traverse(n=>{
      const m=n.userData.tint,d=m?.userData?.dye;
      if(d)m.color.fromArray(running?d.ready:d.idle);
    });
  }
  worklights(inside);
  sky.intensity=inside?1.45:1.13;
  if(inside) $('hints').textContent='站姿装配预览 · 取邻近十盏实装灯 · 未模拟间接光、声音与交互';
  sun.shadow.camera.left=sun.shadow.camera.bottom=inside?-48:-970;
  sun.shadow.camera.top=sun.shadow.camera.right=inside?48:970;
  if(inside){sun.target.position.copy(cam.position);sun.position.copy(cam.position).addScaledVector(direction.normalize(),3420);}
  sun.shadow.camera.updateProjectionMatrix();

  for(const node of doors){
    const a=row[node.name.startsWith('entry')?19:20];
    node.position.x=(node.name.endsWith('L')?-1:1)*route.stroke*a*a*(3-2*a);
  }
  $('readout').textContent=orbit()?'结构预览':Math.round(row[14])+' m  /  '+row[15].toFixed(1)+' m/s';
  $('headline').textContent=orbit()?({orbit:'麦穗站',back:'库后',jetty:'正向泊区',...detailNames})[view]:'麦穗站　/　进近';
  $('ruler').hidden=true;
  $('legend').textContent='采光廊　·　实测进近线';
  $('clock').textContent=t.toFixed(2)+' s';$('scrub').value=t;
  infinity.position.copy(cam.position);skyDots.position.copy(cam.position);
 }
 """+controller[end:]
    start=controller.index('    if(haven){',controller.index('if(station2!==station)'))
    end=controller.index('   if(chair!==pilot)',start)
    controller=controller[:start]+"""
    doors=['entryL','entryR','exitL','exitR'].map(k=>station2.getObjectByName(k));
    if(!doors.every(Boolean)||track.tape.some(row=>row.length!==21))throw Error('主泊位数据缺失');
    release(area,station);station=station2;place(area,station)
   }
 """+controller[end:]
    controller=controller.replace('n.userData.tint?.map?.dispose();','n.userData.tint?.map?.dispose();n.userData.tint?.normalMap?.dispose();')
    html=unit('lookout.html').replace('远望站','麦穗站').replace('src="place.js"','src="granary.js"')
    html=html[:html.index('<button data-c="axis">')]+"""<button data-c="back">背面</button><button data-c="jetty">泊区</button><select id="recipe" aria-label="温室"><option value="plain">缺件</option><option value="fit">安装</option><option value="fan">收成待运</option><option value="picked">已取货</option></select>"""+html[html.index('<button data-c="seat">'):]
    write(SITE/'麦穗站.html',html)
    write(SITE/'granary.js',controller.replace('远望站','麦穗站'))
    return tag(controller,html)

def leaf_surfaces(model):
    """Use the actual two linear maps with GLB's sRGB and +Y conventions."""
    import re
    from PIL import Image
    from crop_press import leaf,png
    # The pigments and root-to-tip tangent field come from the same press
    # used by 973. Only the decoded colour space and texture basis differ.
    maps=leaf()
    g=model.g
    def texture(name,normal):
        a=np.asarray(Image.open(io.BytesIO(maps[name])).convert('RGB'),dtype=np.float32)/255.
        if normal:a[:,:,1]=1.-a[:,:,1]
        else:a=np.where(a<=.0031308,a*12.92,1.055*a**(1./2.4)-.055)
        image=png(a)
        off=len(model.buf);assert off%4==0
        model.buf.extend(image);model.buf.extend(bytes(-len(model.buf)%4))
        bid=model.add('bufferViews',dict(buffer=0,byteOffset=off,byteLength=len(image)))
        idx=len(g.setdefault('images',[]))
        g['images'].append(dict(name=name,bufferView=bid,mimeType='image/png'))
        tid=len(g.setdefault('textures',[]))
        g['textures'].append(dict(source=idx))
        return {'index':tid}
    def colours(key):
        line,=[s for s in unit('seedwalk.py').splitlines() if key+'->SetVectorParameterValue(TEXT("Tint")' in s]
        def triple(t):return [float(x.removesuffix('f'))for x in t.split(',')]
        live,dry=[triple(v)for v in re.findall(r'FLinearColor\(([^()]*)\)',line)]
        assert len(live)==len(dry)==3
        return dict(ready=live,idle=dry)
    return texture('T_Lamina',False),texture('T_Rib',True),[colours(k)for k in ('OuterLeaf','NewLeaf')]

def preview():
    stamp,nodes,soups=geometry()
    # Shared metallics for the hangars. The transmission bands occupy the last
    # two non-opaque slots; acrylic here is not the UE clearcoat shader.
    values=[
        ((.038,.067,.112),.43,.32),((.081,.096,.105),.56,.52),
        ((.246,.314,.216),.44,.34),((.776,.72,.584),.53,.21),
        ((.3,.333,.30),.35,.52),((.586,.506,.336),.445,.352),
        ((.071,.157,.159),.20,.33,(.012,.041,.033)),
        ((.24,.414,.108),.51,.04,(.14,.265,.079)),
        ((.49,.463,.169),.49,.04,(.58,.51,.15))]
    mats=[pbr(n,*x) for n,x in zip(SLOTS,values)]
    mats[6].update(alphaMode='BLEND',doubleSided=True)
    mats[6]['pbrMetallicRoughness']['baseColorFactor'][3]=.39
    quay=[(.016,.025,.033,.54,.29),(.091,.102,.101,.56,.47),(.255,.314,.241,.47,.35),
          (.776,.72,.584,.53,.21),(.30,.333,.30,.35,.52),(.613,.383,.117,.46,.37),(.04,.109,.126,.23,.42),
          (.239,.296,.255,.48,.18),(.49,.43,.31,.48,.14)]
    mats.extend(pbr('quay '+n,v[:3],*v[3:])for n,v in zip(SLOTS,quay))
    idle=unit('grain_berths.inl').split('Shut[Count]={',1)[1].split('};',1)[0]
    shades=[]
    for line in idle.splitlines():
        if 'facing(Owner' not in line:continue
        import re
        v=[float(q)for q in re.findall(r'(?:[0-9]+[.][0-9]*|[.][0-9]+|[0-9]+)',line)]
        assert len(v)==8
        shades.append(pbr('reserve '+SLOTS[len(shades)],v[:3],v[6],v[7],v[3:6]))
    assert len(shades)==7
    mats+=shades
    for n,(k,r,m) in zip(SLOTS,[
        ((.0145,.019,.024),.74,.14),((.068,.084,.087),.53,.49),((.157,.232,.157),.61,.16),
        ((.5,.488,.408),.52,.11),((.315,.334,.322),.39,.65),((.657,.682,.266),.5,.18),
        ((.046,.079,.094),.19,.26),((.775,.66,.497),.38,.14),((.59,.79,.76),.35,.12)]):
        mats.append(pbr('gate '+n,k,r,m))
    model=File(mats)
    for name,a in nodes.items():
        if name in ('plain','fan'):
            # As on the client, both switchable sections get the same
            # opaque finish. Glass continues to transmit behind them.
            a=[(5 if k==6 else k,v,i) for k,v,i in a]
        if name in ('frontage','tail'):a=[(9+k,v,i) for k,v,i in a]
        model.attach(name,mesh=model.mesh(name,a))
    lock={}
    dies,coords,_=library(lock,'crossing126')
    parts=('machining','entryL','entryR','exitL','exitR','beacon')
    assert np.allclose(coords,[[0,-88,0],[0,0,0],[0,88,0]])
    idx={n:model.mesh('cast_'+n,[(25+c,v,i) for c,v,i in dies[n]]) for n in parts}
    shut={n:model.mesh('shut_'+n,[(18+min(c,6),v,i) for c,v,i in dies[n]]) for n in parts if n!='beacon'}
    for k in (0,1):
        deck=model.attach('port'+str(k),at=[0.,0.,420.*k])
        if k:model.g['nodes'][deck]['rotation']=[0.,1.,0.,0.]
        for j,source in enumerate(coords):
            base=model.attach('lock%d_%d'%(k,j),deck,at=pos(source.tolist()))
            for part in parts:
                if k==0 and j==1:
                    if part=='beacon':continue
                    model.attach(part,base,idx[part])
                elif part!='beacon':model.attach('sealed%d_%d_'%(k,j)+part,base,shut[part])
    # Use the same harvest generator, including the service lift and both
    # pressure envelopes. No secondary "web" model to keep in sync.
    from bench_check import geometry as crop_geometry
    spots=[]
    pump,rooms,_=crop_geometry(lights=spots)
    stamp=tag(stamp,pump)
    pigment,rib,dyes=leaf_surfaces(model)
    base=len(mats)
    for k,(tint,r,m,lit) in enumerate([
        ((.016,.023,.031),.68,.193,(0,0,0)), ((.061,.085,.084),.52,.433,(0,0,0)),
        ((.112,.169,.141),.57,.15,(0,0,0)), ((.317,.361,.312),.48,.064,(0,0,0)),
        ((.191,.204,.215),.403,.649,(0,0,0)), ((.584,.193,.016),.557,.027,(0,0,0)),
        ((.1,.158,.159),.155,.094,(0,0,0)), ((.217,.297,.265),.46,.17,(.89,1.1,.97)),
        ((.646,.6,.507),.35,.082,(.97,1.31,1.079)), ((.09,.181,.056),.64,0,(.017,.04,.002)),
        ((.184,.306,.092),.57,0,(.016,.042,.009))]):
        mtl=pbr('growth_'+str(k),tint,r,m,lit)
        if k>=9:
            dye=dyes[k-9]
            mtl.update(doubleSided=True,normalTexture=rib,emissiveFactor=[0.,0.,0.],extras=dict(dye=dye))
            mtl['pbrMetallicRoughness'].update(baseColorFactor=dye['ready']+[1.],baseColorTexture=pigment,roughnessFactor=.466,metallicFactor=0.)
        if k==6:
            mtl.update(alphaMode='BLEND',doubleSided=True)
            mtl['pbrMetallicRoughness']['baseColorFactor'][3]=.144
        mats.append(mtl)
    for name,parts in rooms.items():
        slot={5:10,6:9} if name in ('lettuce','picking') else {}
        model.attach(name,mesh=model.mesh(name,[(base+slot.get(k,k),v,i) for k,v,i in parts]))
    shell=package('harvest',model.bytes())
    pilot=json.loads((SITE/'version.js').read_text('utf8').strip()[17:-2])['pilot']
    route=package('approachms',js(dict(tape=tape(),targets=[[0.,0.,0.]],spots=spots,stroke=lock['strokeM'])).encode())
    engine=viewer()
    rev=tag(engine,shell['digest'],pilot['digest'],route['digest'])
    feed=dict(assembly=rev,controller=engine,station=shell,pilot=pilot,route=route,game='Meadow',track='seed126',mesh=stamp,count=model.tris)
    write(SITE/'grainfeed.js','window.onEdition('+js(feed)+');\n')
    print(rev,model.tris)
if __name__=='__main__':preview()
