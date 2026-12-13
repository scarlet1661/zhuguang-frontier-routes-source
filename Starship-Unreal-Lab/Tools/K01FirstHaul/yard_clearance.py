"""Read-only cross-check in metres: W02 meshes, P1 hulls, signed yard skins, runtime bindings."""
from isolate import OUT,store,digest,load
from yard_stage import source
from district import REFERENCE
import numpy as np
import sys

def check(tag):
    YARD,SIGNATURE,count=source(tag)
    src=YARD.parent/'source'
    w2=YARD.parents[2]/'ART-WORLD-02-near-stations-v1'
    sys.path[:0]=[str(src),str(w2/'source-p1')]
    import yard_check as author, w02m_pieces as model
    author.W02=str(w2)
    assert digest(YARD)==SIGNATURE
    pack=OUT/(tag+'-fixture')/'selection'
    frame=(pack/'WayfarerHangarSigns.cpp').read_text('utf8')
    near=(pack/'WayfarerNearStations.cpp').read_text('utf8')
    assert YARD.read_text('utf8') in frame and "LowerDrum?-V3::UpVector" in frame
    assert 'Axle(1500.,24500.,-5500.)' in near and 'Index(FVector::ForwardVector,-UE_PI*0.5)' in near
    assert 'Rotation=Index*Rotation;' in near and 'P=Axle+Index.RotateVector(P-Axle+FVector(0,0,260))' in near
    assert 'StandOff=LowerDrum?260.:0.' in frame
    # 05's own checker already rotates the mirror assembly. Use the pinned
    # 04 importer to read the *original* W02 hulls, then cross-check 05 below.
    import importlib.util
    initial=source('apron52')[0].parent/'source/yard_check.py'
    assert digest(initial)=='33e9cb6168dbead4817d7f07427d92cd020aa60e912b2c9d3603c4d7b2728778'
    spec=importlib.util.spec_from_file_location('stock_p1',initial)
    stock=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stock)
    stock.W02=str(w2)
    yard,others,_,_=stock.p1()
    prims=author.parse(YARD.read_text('utf8'))
    assert len(prims)==count
    mirrors=[o for o in others if o['id'].startswith('GreenhouseB_Mirrors/')]
    assert len(mirrors)==6
    report={'fixture':tag,'yard':SIGNATURE,'nearStationsSource':digest(pack/'WayfarerNearStations.cpp')}
    # Independent site-coordinate transform. The local drum axis is +Y in site, +X in UE.
    rot=np.array([[0.,0.,1.],[0.,1.,0.],[-1.,0.,0.]])
    axle=np.array([245.,15.,-55.])
    def clock(points):return (points-axle+[0.,0.,2.6])@rot.T+axle
    def corners(p):return p['pts'] if 'pts' in p else author.corners(p)
    before={item['id'].split('/')[-1] for item in yard.values() for mirror in mirrors if 'A' in item and author.gap(mirror,item)<0}
    assert {'deck','stack_3_0','stack_3_1','stack_4_0','stack_4_1'}<=before
    report['beforeByOriginalHull']=sorted(before)
    # A strictly separating plane is stronger than a triangle-surface intersection test.
    after=np.vstack([clock(corners(m)) for m in mirrors])
    dressing=np.vstack([corners(p) for p in prims])
    oldYard=np.vstack([corners(p) for p in yard.values()])
    if count==314:
        fresh=[i for i in author.p1()[1] if i['id'].startswith('GreenhouseB_Mirrors/')]
        assert len(fresh)==len(mirrors)
        for m,revised in zip(mirrors,fresh,strict=True):
            assert revised['id']==m['id']
            assert np.max(abs(clock(corners(m))-corners(revised)))<.00001
        report['yard05MirrorBindingsChecked']=len(fresh)
    limit=max(dressing[:,0].max(),oldYard[:,0].max())
    assert after[:,0].min()-limit>0
    report['metresPastYardAndSkins']=float(after[:,0].min()-limit)
    report['lod']=[]
    for level in range(3):
        shade=model.mirrors(level,1)['']
        wing=clock(np.vstack([x['V'] for x in shade.shells]))
        block=np.vstack([x['V'] for x in model.storage_yard(level)[''].shells])
        d=float(wing[:,0].min()-max(block[:,0].max(),limit))
        assert d>0
        report['lod'].append(dict(level=level,siteXClearanceAtLeastMetres=d))
    report["endBoss"]=[]
    for m in mirrors:
        new=dict(m,c=clock(m['c']),A=m['A']@rot.T)
        for o in others:
            if o['id'].startswith('GreenhouseB_Mirrors/'): continue
            gap=author.gap(new,o,o.get('normals',[]))
            if gap>0:continue
            # P1's last 8 m proxy covers a 32 m ring radius even over the 12 m axle.
            # Require separation from the actual end and the wider drum separately.
            assert o['id']=='GreenhouseB/drum' and abs(abs(o['pts'][:,1].mean()-15.)-73.)<.001
            v=corners(new)-axle
            axial=float(abs(v[:,1]).min()-69.)
            normal=np.array([12.1,0.,np.sign(new["c"][2]+55.)*6.]) if "struts" in m["id"] else np.array([1.,0.,0.])
            radial=float((v@(normal/np.linalg.norm(normal))).min()-12.07)
            assert axial>0 and radial>0,(m['id'],axial,radial)
            report["endBoss"].append(dict(name=m['id'],axialMarginM=axial,radialMarginM=radial,proxyOverlapM=float(-gap)))
    # B's heated glazing and solar collector collars use the very same transverse basis.
    # Even the strut's 3.29 x 3.06 m collar and its 2.66 m root cap stay outboard.
    assert 245.+9.5-3.3>limit
    # Channel heels seat on the radial boss, each strut starts inside its shoe.
    assert 12.>np.hypot(6.,9.28) and 11.7<9.5+2.6<12.58 and np.allclose(rot@rot.T,np.eye(3))
    # Frame lip extends beyond the glass, its innermost edge still clears the 12.07 m boss.
    assert 36.6-(26.585+.75*.55)/np.hypot(1.,.55)>12.07
    rows=[p for p in load(REFERENCE)['pieces'] if 'Meadow_GreenhouseB_Mirrors' in p['id']]
    assert len(rows)==7
    assert all(p['id']=='SM_W02_Meadow_GreenhouseB_Mirrors' or p['id'].startswith('C_meadow_W02_Meadow_GreenhouseB_Mirrors__') for p in rows)
    report['pivots']={p['id']:(clock(np.array(p['positionCm'])[[1,0,2]]/100)[[1,0,2]]*100).tolist() for p in rows}
    store(pack.parent/'yard-clearance.json',report)
    print(report['beforeByOriginalHull'],report['metresPastYardAndSkins'],report['lod'])

if __name__=='__main__':check(sys.argv[1])
