"""Probe the same indexed solids as the viewer, in station metres.
Clear space between decks is a precondition for access, not a gameplay assertion.
"""
import sys,json
import numpy as np
from lookout import library,CACHE
from orbit_verify import cut,extent

def real_faces(prims):
    # Convert the GLB copy back to the common station datum.
    return np.concatenate([a[i.reshape(-1,3),:3] for _,a,i in prims])[:,:,[2,0,1]]*[-1.,1.,1.]

def run(version='crossing126'):
    meta={}
    parts,points,_=library(meta,version)
    hull=np.concatenate([real_faces(parts[s]) for s in ('arc','primary','axial','shadeFrame')])
    ribs=np.concatenate([real_faces(parts[s]) for s in ('spine','transfer','terminal','portA','portB','portC','storeA','storeB','storeC')])
    hardware=np.concatenate([real_faces(parts[k]) for k in ('machining','beacon')])
    doors=[real_faces(parts[k]) for k in ('exitL','exitR')]
    opened=np.concatenate([d+[0.,s*meta['strokeM'],0.] for d,s in zip(doors,(-1.,1.))])
    apron=np.concatenate([ribs]+[hardware+a for a in points]+[opened+a for a in points])
    c,n=map(np.array,meta['stationAxis'])
    outer=real_faces(parts['arc']).reshape(-1,3)-c
    radius=np.linalg.norm(np.cross(outer,n),axis=1)
    # Outermost structural arris, excluding the narrow skin rolls.
    heading=np.arctan2(outer[:,1],outer@np.cross([0.,1.,0.],n))
    band=np.zeros(240)
    np.maximum.at(band,(np.degrees(heading)/1.5).astype(int)%240,radius)
    boundary=band[band>0]
    obs=dict(source=meta['meshVersion'],axis=[c.tolist(),n.tolist()],edgeRadiusRangeM=[float(min(boundary)),float(max(boundary))],
         sectors=len(meta['districts']),sockets=points.tolist(),checks=0,blocked={},shutObstructs=[],openSillM=-1.63)
    # Check the open perimeter of the exact fitted casting against each
    # independent chamber. Discard internal folds with two opposite edges.
    def lip(mesh):
        f=real_faces(parts[mesh])
        e=np.concatenate([f[:,[i,(i+1)%3]] for i in range(3)])
        e=e[(np.abs(e[:,:,0]-50.26)<.0003).all(1)&(np.linalg.norm(e[:,1]-e[:,0],axis=1)>1.20)]
        q=np.rint(e[:,:,1:]*1000).astype(np.int64)
        key=np.sort(q[:,:,0]*100_000+q[:,:,1],axis=1)
        _,idx,freq=np.unique(key,axis=0,return_index=True,return_counts=True)
        return e[idx[freq==1]]
    body=lip('machining')
    flange=body[(np.abs(body[:,:,1])<24.9).all(1)]
    assert len(flange)==10
    fit=0.
    for i in range(3):
        recv=lip('port'+'ABC'[i])-points[i]
        pairs=np.concatenate([recv,recv[:,::-1]])
        miss=np.linalg.norm(flange[:,None]-pairs[None],axis=3).max(2).min(1)
        assert miss.max()<.001,('gate return','ABC'[i],miss)
        fit=max(fit,float(miss.max()))
    obs['gateLips']={'perDistrict':30,'maxMismatchMM':round(1000*fit,4),'instances':18}
    # The drum is in a separate material/bake group. Match boundary
    # edges, not projected silhouettes or individual corner points.
    def rim(mesh):
        faces=real_faces(parts[mesh])
        faces=faces[np.linalg.norm(np.cross(faces-c,n),axis=2).min(axis=1)<321]
        edges=np.concatenate([faces[:,[i,(i+1)%3]] for i in range(3)])
        q=np.rint((edges-c)*1000).astype('int64')
        v=np.sort((q[:,:,0]*2_000_000+q[:,:,1])*2_000_000+q[:,:,2],axis=1)
        v,cnt=np.unique(v,axis=0,return_counts=True)
        return {tuple(e) for e in v[cnt==1]}
    common=len(rim("arc")&rim("axial"))
    assert common==3*2*(36+4),('bearing seat',common)
    obs['drumConnections']={'sharedEdges':common}
    def test(k,tag,T,left,right,datum=0):
        lo,hi=np.array(left)+datum,np.array(right)+datum
        hit=cut(T,lo,hi)
        obs['checks']+=1
        if hit.any():obs['blocked'][str(k)+'/'+tag]=dict(faces=int(hit.sum()),bounds=extent(T[hit]-datum))
    steps=np.asarray(meta['stairs'])
    run=steps[:,0];height=np.r_[steps[-1,2],steps[:-1,2]]
    assert len(run)==65 and abs(height[-1]-8.4)<1.e-4 and np.all((np.diff(height)>.14)&(np.diff(height)<.165))
    assert np.min(np.diff(run))>.31 and np.sum(np.diff(run)>1.6)==4
    assert np.ptp(steps[:,1])<.001
    obs['public']={'steps':len(steps)-1,'span':float(run[-1]-run[0]),'rise':float(height[-1]-height[0])}
    # Compare exported triangles of each real pier with their curved
    # receivers. A ray cleared for a ship does not imply a closed fascia.
    face=real_faces(parts['terminal'])
    edges=np.concatenate([face[:,[i,(i+1)%3]] for i in range(3)])
    rails=edges[(np.abs(np.abs(edges[:,:,2]-6.)-23.1)<.0002).all(1)&(np.ptp(edges[:,:,2],axis=1)<.0002)]
    assert len(rails)==2*3*2*9
    # For each edge demand both endpoints of the same counterpart in
    # the same mesh, including the two far-face landings in reverse.
    peak=0.
    for j,b in enumerate(meta['districts']):
        b=np.array(b)
        T=(hull-b[0])@b[1:].T
        near=T[(T[:,:,0].max(1)>-178)&(T[:,:,1].min(1)<150)&(T[:,:,1].max(1)>-150)&(T[:,:,2].min(1)<35)&(T[:,:,2].max(1)>-23)]
        band=near[(np.abs(np.abs(near[:,:,2]-6.)-23.1)<.0005).sum(1)>=2]
        pairs=np.concatenate([band[:,[i,(i+1)%3]] for i in range(3)])
        rev=np.concatenate([pairs,pairs[:,::-1]])
        defect=np.linalg.norm(rails[:,None]-rev[None],axis=3).max(2).min(1)
        assert defect.max()<.001,(j,'pier edge',rails[defect.argmax()].tolist(),defect.max())
        peak=max(peak,float(defect.max()))
        obs['landedEdges']={'count':int(len(rails)*(j+1)),'maxMismatchMM':round(1000*peak,4)}
        union=np.concatenate((apron,near))
        high=union.max(axis=1);low=union.min(axis=1)
        for i,off in enumerate(points):
            key=chr(j+65)+str(i+1)
            for what,lo,hi in [
              ('arrival',[56.,-25.,-16.],[1950.,25.,22.]),
              ('hold',[-39.,-12.,-1.49],[47.,12.,13.2]),
              ('rear cart',[-102.,-4.,-1.48],[-38.,4.,4.8]),
              ('walk',[-run[0]+.005,-12.54,-1.46],[-34.,-10.26,1.03]),
              ('overpass',[-145.,-12.54,8.53],[-run[-1],-10.26,11.1])]:
                test(key,what,union,lo,hi,off)
            mid=steps[0,1]
            # Adjacent risers are below knee level. Each landing must also
            # clear the swept upper body and a tall passenger with a pack.
            local=(low[:,0]<off[0]-run[0]+.5)&(high[:,0]>off[0]-run[-1]-.5)&(low[:,1]<off[1]+mid+1.5)&(high[:,1]>off[1]+mid-1.5)
            top=union[local]-off
            for n,(start,stop) in enumerate(zip(run,run[1:])):
                z=height[n+1]
                test(key,'step '+str(n),top,[-stop+.002,mid-1.14,z+.02],[-start-.002,mid+1.14,z+2.57])
                test(key,'shoulder '+str(n),top,[-stop-.36,mid-1.14,z+.60],[-start+.36,mid+1.14,z+2.18])
            if cut(np.concatenate(doors),np.array([-48.,-12.54,-1.46]),np.array([-46.,-10.26,1.03])).any():
                obs['shutObstructs'].append(key)
        test(j,'concourse',union,[-146.,-131.,8.53],[-144.,131.,11.10])
        for a in (-118.,-106.):
            test(j,'goods '+str(a),union,[a-3.3,-131.,-1.42],[a+3.3,131.,4.77])
    # Physical corridors above belong to all 18 pressure shells. Only
    # the assigned inner lock has fitted furniture and a pedestrian wicket.
    panels=np.concatenate([real_faces(parts[k]) for k in ('hall','floorFinish','railGlass')])
    gates=[real_faces(parts[name]) for name in ('lockL','lockR')]
    opening=np.concatenate([a+[0.,h*.99,0.] for a,h in zip(gates,(-1.,1.))])
    air=real_faces(parts['fence'])
    chairs=[real_faces(parts[k])+[-140.4,y,8.45] for y,k in [(-17.55,'island'),(-5.25,'rest')]]
    close=np.concatenate([panels,air,opening]+chairs)
    mid=steps[0,1]
    assert cut(np.concatenate(gates),np.array([-56.48,mid-.48,-1.45]),np.array([-55.72,mid+.48,.54])).any()
    for k,(i,j) in enumerate(((-55.78,-47.5),(-56.52,-55.78),(-62.98,-56.52))):
        test('person','neck '+str(k),close,[i,mid-.835,-1.47],[j,mid+.835,.948])
    stairset=panels[(panels[:,:,0].max(1)>-91.)&(panels[:,:,0].min(1)<-62.)]
    for i,(x,bottom) in enumerate(zip(run[:-1],height[1:])):
        test('person','flight '+str(i),stairset,[-run[i+1]-.337,mid-1.22,bottom+.34],[-x+.337,mid+1.22,bottom+2.34])
    test('person','bridge',close,[-157.9,mid-1.18,8.59],[-89.86,mid+1.18,10.87])
    for d in (-1.,1.):
        test('person','by seating '+str(d),close,[-139.39,mid+d*6.15-2.77,8.57],[-134.,mid+d*6.15+2.77,10.73])
        test('person','clear bay '+str(d),close,[-151.02,mid+d*6.15-2.77,8.57],[-147.,mid+d*6.15+2.77,10.73])
    test('person','shell center',close,[-146.,mid-20.9,8.57],[-144.,mid+20.9,10.94])
    for x in (-106.,-118.):
        test('freight','overhead '+str(x),panels,[x-3.3,-131.,-1.42],[x+3.3,131.,4.77])
    # A real 12 cm shutter remains behind its cladding. Check both in
    # one swept box, using the lowest point of either moving component.
    gate=real_faces(parts['splitDoor'])
    rack=real_faces(parts['balance'])
    zmin=min(-1.615,float(gate[:,:,2].min()))
    test('scale','rolling gate + seal',rack,[-2.60,24.20,zmin],[2.60,24.41,8.82])
    throat=rack[(rack[:,:,1].max(1)>24.20)&(rack[:,:,1].min(1)<24.41)]
    assert len(throat) and throat[:,:,2].max()<zmin-.0079
    obs['threshold']={'gapMM':round(float(1000*(zmin-throat[:,:,2].max())),4),'line':[]}
    for side in (-1.,1.):
        x=1.85*side
        lane=rack[(abs(rack[:,:,0]-x)<.55).all(1)&(rack[:,:,2].max(1)>-1.316)]
        ends=lane[:,:,1]
        low=ends[ends<=24.20].max();high=ends[ends>=24.41].min()
        assert 0.<high-low<.47 and low<24.20<24.41<high
        obs['threshold']['line'].append(dict(x=x,rollerClearance=round(float(high-low),4)))
    obs['linearTracks']=[]
    solids={name:real_faces(parts[name]).reshape(-1,3) for name in ('wagon','tanker','gantry','yoke','straps')}
    def full(idx):
        a=np.asarray(meta['trains'][idx]);times=np.arange(5121)*.05
        assert np.all(np.diff(a[:,0])>0.) and a[0,0]==0. and a[-1,0]==256.
        assert abs(a[0,1:]-a[-1,1:]).max()<1.e-6
        return np.array([np.interp(times,a[:,0],row) for row in a[:,1:].T])
    for k,x in enumerate((-106.,-118.)):
        cars=[full(k*8+i) for i in range(8)]
        assert all(np.max(abs(a[2]+x))<.000001 for a in cars)
        rail,vessel=cars[:2]
        assert np.max(abs(rail[1]+1.49))<.000001
        carried=(vessel[1]>rail[1]+.00001)
        assert np.any(carried) and np.any(~carried)
        assert np.max(abs(rail[0,~carried]-vessel[0,~carried]))<.00001
        assert np.allclose(abs(vessel[0,carried]),119.3)
        assert np.max(abs(np.diff(rail[0])))<.48
        assert abs(np.min(rail[0])+119.3)<.0001 and abs(np.max(rail[0])-119.3)<.0001
        for s in (-1.,1.):
            tool=2 if s<0 else 5
            top,yoke,rope=cars[tool:tool+3]
            assert all(np.max(abs(obj[0]-119.3*s))<.00001 for obj in (top,yoke,rope))
            assert np.max(abs(top[1]+solids['gantry'][:,2].max()-16.108))<.00001
            assert np.max(abs(rope[1]+rope[3]*16.08-(top[1]+16.08)))<.00001
            assert np.max(abs(rope[1]+rope[3]*7.81-(yoke[1]+5.33)))<.00001
            held=carried&(vessel[0]*s>0)
            assert np.max(abs(vessel[1,held]-yoke[1,held]))<.00001
            clear=(abs(vessel[0]-119.3*s)<10.6)&(abs(vessel[0]-119.3*s)>.001)
            assert np.min(yoke[1,clear]+4.4-(vessel[1,clear]+4.61))>2.2
            test('hoist',f'{k}/{s}',ribs,[x-3.07,s*119.3-8.41,2.9],[x+3.07,s*119.3+8.41,16.106])
        for name,datum in [('wagon',0.),('tanker',1.3)]:
            body=solids[name];lo=body.min(axis=0);hi=body.max(axis=0)
            assert abs(rail[0]).max()+abs(body[:,1]).max()<131
            assert abs(body[:,0]).max()<=3.10 and hi[2]<=4.62 and abs(lo[2]-datum)<.0003
            if name=='wagon':
                for s in (-1.,1.):assert (abs(body[body[:,2]<.002,0]-s*2.52)<.158).any()
            obs['linearTracks'].append(dict(part=name,track=k,extents=[lo.tolist(),hi.tolist()],
                sweep=len(rail[0]),railDatum=rail[1,0],endMargin=132.-abs(rail[0]).max()-abs(body[:,1]).max()))
    print(obs['source'],obs['edgeRadiusRangeM'],obs['checks'],len(obs['blocked']),len(obs['shutObstructs']))
    for k,d in list(obs['blocked'].items())[:6]:print(k,d)
    assert not obs['blocked'] and len(obs['shutObstructs'])==18
    assert max(boundary)-min(boundary)<.2 and len(boundary)>230
    (CACHE/'aisles.json').write_text(json.dumps(obs,ensure_ascii=False,indent=2),'utf-8')
if __name__=='__main__':run(*sys.argv[1:])
