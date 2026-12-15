"""A second district on the same offline viewer. No proxy meshes."""
from lookout import (HERE,SITE,OUT,CACHE,File,lib,js,tag,write,package,data,T,pos)
from orbit_verify import compile_dump,cpp,cut
from darkroom import source_set
from flux import body
from sailing_envelope import departures
from pathlib import Path
import numpy as np
import json, io, struct, re, sys

def geometry(name,template=False,occupied=None,bodies=None):
    if bodies is not None and occupied is None:raise ValueError("nav shapes require passenger decks")
    s=body(source_set(name))
    # Limit the editor translation unit to the actual dependencies.
    s=s[:s.index('struct ShipmentArm')]+s[s.index('struct Keel : OrbitPier'):]
    s+=(HERE/'tramway.inl').read_text('utf8')+'\n'
    if occupied is not None:
        from promenade_source import interior
        stock=interior(lambda n:(HERE/n).read_text('utf8'))
        end=stock.index('\n}',stock.index('static void seathouse('))+2
        s+='\n'+stock[:end]+'\n'
        s+=(HERE/'haven_inside.inl').read_text('utf8')
    s+=(HERE/'lookout_dump.inl').read_text('utf8').split('static void build()')[0]+"""
int main(){
    if(fopen_s(&rows,"scan.bin","wb")!=0)return 1;
    {Metal M;Crown a(M);a.reserve();wire("closed",M);}
#ifndef ZG_SEALED_ONLY
    {Metal M;Crown a(M);a.customs();a.station();a.transitDecks();wire("yard",M);}
    {Metal M;Crown a(M);a.works();wire("ways",M);}
    {Metal M;Crown a(M);a.supports();wire("struts",M);}
    {Metal M;Crown a(M);a.berthHouse();a.headstock(false);wire("shore",M);}
    {Metal M;HighLine t(M);t.viaduct();wire("track",M);}
    {Metal M;HighLine t(M);t.coach();wire("car",M);}
#endif
    {Metal M;HighLine t(M);number(0);vec(t.at(151.,0.,-31.47));vec(t.run);vec(t.CentreLine);vec(t.Axial);}
    return fclose(rows);
}
"""
    if occupied is not None:
        s=s.replace('    {Metal M;HighLine t(M);number(0);','''    {Metal M;HavenRoom a(M);a.buildSpace();wire("lobby",M);}
    {Metal M;HavenRoom a(M);a.walkingMat();wire("runner",M);}
    {Metal M;HavenRoom a(M);a.stepRun();wire("rise",M);}
    {Metal M;HavenRoom a(M);a.window(true);wire("panes",M);}
    {Metal M;HavenRoom a(M);a.grate();wire("guard",M);}
    for(int i=0;i<2;i++){
        {Metal M;seathouse(M,i!=0);wire(i?"stool":"bench",M);}
        {Metal M;HavenRoom a(M);a.leaf(i?1.:-1.);wire(i?"leafR":"leafL",M);}
    }
    {Metal M;HighLine t(M);number(0);''').replace('vec(t.Axial);}', '''vec(t.Axial);}
    HavenRoom::illumination([](V3 a,V3 b,double cd,double rad,bool warm){vec(a);vec(b);vec({cd,rad,double(warm)});});
    vec({});vec({});vec({});
    for(int k:{1,2})vec(HavenRoom::stairDatum(k));
    HavenRoom::benches([](V3 o,V3 a,V3 b,bool table){vec(o);vec(a);vec(b);vec({double(table),0.,0.});});
    vec(HavenRoom::kitBase());
    HavenRoom::deckBodies([](V3 o,V3 a,V3 b,int wall){vec(o);vec(a);vec(b);vec({double(wall),0.,0.});});''')
    if template:s="#define ZG_SEALED_ONLY\n"+s
    ident=tag(s,cpp())
    stream=io.BytesIO(compile_dump(s))
    def count():return struct.unpack('<I',stream.read(4))[0]
    nodes={};soups={}
    while n:=count():
        label=stream.read(n).decode()
        nodes[label]=prims=[]
        points=[]
        for k in range(9):
            m,j=count(),count()
            v=np.frombuffer(stream.read(m*32),'<f4').reshape(-1,8)
            i=np.frombuffer(stream.read(j*4),'<u4')
            if len(i):
                assert len(i)%3==0 and i.max()<m and np.isfinite(v).all()
                prims.append((k,v,i))
                native=v[:,[2,0,1]].astype(float);native[:,0]*=-1.
                points.append(native[i].reshape(-1,3,3))
        soups[label]=np.concatenate(points)
    def vec():return np.frombuffer(stream.read(24),'<f8').copy()
    c,d,centre,normal=(vec() for _ in range(4))
    if occupied is not None:
        lamps=[]
        while True:
            a,b,t=vec(),vec(),vec()
            if not t.any():break
            lamps.append((pos(a),pos(b),t.tolist()))
        occupied['spots']=lamps
        for i in (1,2):
            occupied['rise'+str(i)]=('rise',vec(),-np.pi/2)
        for i in range(5):
            a,axis,other,desk=vec(),vec(),vec(),vec()
            occupied['seat'+str(i)]=('stool' if desk[0] else 'bench',a+[0.,0.,.002],float(np.arctan2(axis[1],axis[0])))
        from quay_factory import issue_desk
        nodes['steward'],soups['steward']=issue_desk()
        occupied['desk1']=('steward',vec(),-np.pi/2)
        while stream.tell()<stream.getbuffer().nbytes:
            centreline,along,half,kind=vec(),vec(),vec(),vec()
            if bodies is not None:bodies.append((centreline,along,half,int(kind[0])))
        assert not stream.read()
        for nm,(key,offset,angle) in list(occupied.items())[1:]:
            sn,co=np.sin(angle),np.cos(angle)
            soups[nm]=soups[key]@np.array(((co,sn,0.),(-sn,co,0.),(0.,0.,1.)))+offset
        # Stations are optically pressurised in this viewing mode.
        for k,i in (('leafR',1),('leafL',-1)):soups[k]+=[0.,.99*i,0.]
    return ident,nodes,soups,c,d,centre,normal

def clearance(soups,c,d):
    track=soups['car']
    rigid=np.concatenate([soups[n] for n in ('yard','shore','track','ways','struts','hall','traveller','retainer','districts')])
    # Car envelope includes both stops, the space swept by the end bogies
    # and the clearance between tracks. Check only the new static envelope.
    offsets=[c+offset*d for offset in [0.,170.]]
    train=np.concatenate([track+p for p in offsets])
    lo=train.min((0,1));hi=train.max((0,1))
    sweep=int(cut(np.concatenate([soups[n] for n in ('yard','shore','ways','struts','hall','traveller','retainer')]),lo-.10,hi+.10).sum())
    # Local X is always along the ship's forward vector at the gate.
    dock=int(cut(rigid,[-47.,-12.,-.84],[80.,12.,11.]).sum())
    corridor=int(cut(rigid,[80.,-34.,-34.],[1850.,34.,34.]).sum())
    legs=departures(np.concatenate([rigid,train]))
    errors=sweep+dock+corridor+sum(v['departureHits']+v['outgoingHits']+v['oldRay10m'][0] for v in legs.values())
    return dict(sweep=sweep,limits=[lo.tolist(),hi.tolist()],dock=dock,corridor=corridor,legs=legs,errors=errors)

def tape(run):
    rows=[]
    for st in data(OUT/'tests'/run/'samples.json'):
        c=st.get('scene',{})
        if c.get('local')!='haven' or not st['sit'] or st.get('outside') or st['speed']<=1.:continue
        if rows and st['time']-rows[0][0]>15.0:break
        p=np.array(c['inBay'])*.01
        f=np.asarray(c['attitude']);r=np.cross([0.,0.,1.],f)
        r/=np.linalg.norm(r);u=np.cross(f,r)
        basis=np.column_stack([f,r,u])
        view=basis@np.array(c['f'])
        sun=basis@(-np.asarray(c['incident']))
        eye=p+basis@(np.array(c['eye'])*.01)
        rail=next(g['shuttle'] for g in c['district']['groups'] if g['id']=='haven')
        rows.append([st['time'],*pos(eye),*pos(view),*pos(u),*pos(sun),rail,float(np.linalg.norm(p)),st['speed'],*pos(f),float(c['frontGate']),float(c['backGate'])])
    arr=np.array(rows);arr[:,0]-=arr[0,0]
    assert len(rows)>60 and np.all(np.isfinite(arr)) and np.all(np.diff(arr[:,0])>=0.)
    return arr.round(7).tolist()

def build(name='crossing131',run='deliver126'):
    start=T()
    occupied={}
    ident,nodes,soups,c,d,centre,normal=geometry(name,occupied=occupied)
    from quay_factory import hall,sectors,gate_checks,rail_plant,TRACK_ZERO
    nodes['hall'],soups['hall']=hall()
    for label,(mesh,world) in rail_plant().items():nodes[label],soups[label]=mesh,world
    cells=list(sectors(centre,normal,4))
    soups['districts']=np.concatenate([soups['closed']@m+org for k,org,m,a in cells if k])
    bounds=clearance(soups,c,d)
    from lookout import library
    lock={}
    groups,sockets,_=library(lock,'crossing126')
    sweep=gate_checks(soups,centre,normal,groups,4)
    bounds['ports']=sweep; bounds['errors']+=sweep['errors']
    if sweep['errors']: print('pier faults',[(t['sector'],t['bay'],t['sweptHits'],t['openFrameHits'],t['mouthHits']) for t in sweep['doors'] if t['sweptHits']+t['openFrameHits']+t['mouthHits']])
    print('dock, corridor, train, total',*(bounds[k] for k in ('dock','corridor','sweep','errors')))
    write(CACHE/'haven-clearance.json',js(dict(source=ident,**bounds)))
    if bounds['errors'] and '--study' not in sys.argv:raise RuntimeError('clearances')
    # dawn() has its own warm composite and cold dielectric, distinct
    # from Farwatch. Resolve the same runtime palette in the web scene.
    from lookout import rawpaint, pbr, SLOTS
    from footrail import DAWN_FINISH as init
    palette=[rawpaint(ln) for ln in init.splitlines() if 'metalFinish({' in ln]
    assert len(palette)==len(SLOTS)
    model=File([pbr(n,*v) for n,v in zip(SLOTS,palette)])
    glaze=pbr('Laminated sight pane',[.156,.219,.267],.125,.27,[.008,.016,.025])
    glaze.update(alphaMode='BLEND',doubleSided=True)
    glaze['pbrMetallicRoughness']['baseColorFactor'][3]=.082
    gx=model.add('materials',glaze)
    # Follow yardRoom's slot substitutions without inventing a second
    # palette for the preview. All implicit slots keep the station's paint.
    from millwork import web, LINES
    coat=web(model)
    surface={}
    for kind in LINES:
        surface[kind]=model.add('materials',pbr('way_'+kind,[1,1,1],1,1))
        coat(surface[kind],kind)
    trims={3:surface['Vitreous'],4:surface['Rim']}
    floor={**trims,2:surface['Transit'],4:2}
    furniture={**trims,3:surface['Canvas'],6:surface['Saddle']}
    for nm,prims in nodes.items():
        if nm=='closed': continue
        remap=floor if nm=='runner' else {6:gx} if nm=='panes' else furniture if nm in ('bench','stool') else trims if nm in ('lobby','rise','leafL','leafR','guard','steward') else {}
        mesh=model.mesh(nm,[(remap.get(k,k),v,i) for k,v,i in prims])
        if nm in ('rise','bench','stool','steward'):
            for item,(key,at,turn) in list(occupied.items())[1:]:
                if key==nm:
                    idx=model.attach(item,at=pos(at),mesh=mesh)
                    model.g['nodes'][idx]['rotation']=[0.,float(np.sin(-turn*.5)),0.,float(np.cos(turn*.5))]
        elif nm=='leafL' or nm=='leafR':model.attach(nm,mesh=mesh,at=[-.99 if nm=='leafL' else .99,0.,0.])
        elif nm in ('traveller','retainer'):model.attach(nm,at=pos(TRACK_ZERO),mesh=mesh)
        else:model.attach(nm,mesh=mesh)
    casting=model.mesh('reserve',nodes['closed'])
    # Load the ACTUAL pressings shared with the observation ring. These are
    # also the inputs to the reserve door package, not surrogate door cards.
    assert len(sockets)==3 and np.array_equal(sockets[:,1],[-88.,0.,88.])
    parts=('machining','entryL','entryR','exitL','exitR','beacon')
    ids={k:model.mesh('works_'+k,groups[k]) for k in parts}
    for k,org,r,a in cells:
        parent=model.attach('HavenDock'+str(k),at=pos(org))
        if k:
            model.g['nodes'][parent]['rotation']=[*pos(normal*np.sin(-.5*a)),float(np.cos(.5*a))]
            model.attach('hull'+str(k),parent,casting)
        for i,p in enumerate(sockets-sockets[2]):
            base=model.attach(f'berth{k}_{i}',parent,at=pos(p.tolist()))
            for n in parts:
                active=k==0 and i==2
                if n=='beacon' and active:continue
                model.attach(('' if active else f'reserve{k}_{i}_')+n,base,ids[n])
    shell=package('haven',model.bytes())
    master=json.loads((SITE/'version.js').read_text('utf8').strip()[17:-2])
    pilot=master['pilot']
    assert (SITE/pilot['file']).is_file()
    # Use the other stand's R34 source and GLTF viewer. Its door system is
    # distinct: the existing game hangar is not provided as substitute GLB.
    route=package('outbound',js(dict(tape=tape(run),spots=occupied['spots'],axis=[pos(centre),pos(normal)],stroke=lock['strokeM'],targets=[[0.,0.,0.]],rail=[pos(c),pos(d)])).encode())
    controller=(HERE/'lookout.js').read_text('utf8')
    html=(HERE/'lookout.html').read_text('utf8').replace('远望站','启明港').replace('<body>','<body data-haven>').replace('进近','出港')
    html=html.replace('src="place.js"','src="outlook.js"')
    startnav=html.index('</button>',html.index('<button data-c="axis">'))+9
    html=html[:startnav]+'<button data-c="back">背面</button><button data-c="jetty">出港区</button><button data-c="tram">高架</button>'+html[html.index('<button data-c="seat">'):]
    assert 'data-haven' in html
    write(SITE/'启明港.html',html)
    write(SITE/'outlook.js',controller)
    engine=tag(controller,html)
    revision=tag(shell['digest'],pilot['digest'],route['digest'],engine)
    feed=dict(assembly=revision,controller=engine,station=shell,pilot=pilot,route=route,game=name,track=run,mesh=ident,count=model.tris)
    write(SITE/'outbound.js','window.onEdition('+js(feed)+');\n')
    print(ident,model.tris,round(T()-start,3),'s')
if __name__=='__main__':build(*(k for k in sys.argv[1:] if k!='--study'))
