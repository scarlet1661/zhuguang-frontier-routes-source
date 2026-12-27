"""Check shipped controller and S100 table geometry, in ship centimetres.
Keep the continuous containment checks separate from the exact mechanical samples.
"""
import json,sys,re,hashlib
from pathlib import Path
import numpy as np
from bench_fit304 import decode,solids
import bank_model as bm
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
OUT=LAB/'Automation/Evidence/K01FirstHaul'
def gxy(v):
    return np.array(v.bounding_box())
def placed(tool,y=0.):
    return {k:v.translate((-2.,y,0.))for k,v in tool.solids().items()}
def scope_check(raw,parts,cpp):
    import lab_plate as lp
    data=lp.make()
    codes=bm.source(data).split('case 10:{')[1].split('case 30:{')[0]
    assert codes.split('return true;}')[:11]==cpp.split('case 10:{')[1].split('return true;}')[:11]
    assert 'const FVector axis(-944.74295989,0.21625,111.22845663);' in cpp
    near={k:v for k,v in raw.items() if min(np.minimum(v.max((0,1)),[-930,83,152])-np.maximum(v.min((0,1)),[-965,-50,90]))>0}
    # Undo the GLB right-handed Y-up conversion, including triangle winding.
    pieces={code:np.vstack(list(v.values()))[:,[0,2,1]].reshape(-1,3,3).astype(float)[:,::-1,:]*100. for code,v in data.items()}
    assert np.allclose(pieces[13].min((0,1)),[-962.2,-40.5,92.06],atol=.001,rtol=0)
    pads=[lp.console(x).parts['isolators'][1].min_gap(parts['deck pad'],2.)for x in (10,13)]
    assert max(pads)<.001
    for code,part in pieces.items():
        for key,test in near.items():
            assert lp.cross(part,test)is None,(code,key)
    for angle in np.linspace(0.,lp.CLOSED,97):
        test=lp.roll(pieces[16],angle)
        for name,shape in near.items():assert lp.cross(test,shape)is None,(name,angle)
    return dict(neighbours=len(near),groups=len(pieces),padGapCm=pads,lidPoses=97)

def verify(ref):
    assert __debug__
    desk=LAB.parent/'Starship-Interior/artifacts/gameplay-art/HarborDesk/Desk100/asset'
    base=Path(ref)
    runtime=(base/'WayfarerKestrelHelm.cpp').read_text('utf8')
    cassette=bm.source().split('switch(id){')[1].split('case 7:{')
    assert cassette[0]+'case 7:{'+cassette[1].split('return true;}')[0]in runtime
    pack=(HERE/'bench100.inl').read_text('utf8')
    assert all(line.strip()in runtime for line in pack.splitlines()if len(line)>120)
    door=OUT/'tests/bench304-fit/measured.json'
    witness=json.loads(door.read_text('utf8'))
    assert witness['sha256']['source/bench100.inl']==hashlib.sha256((desk.parent/'source/bench100.inl').read_bytes()).hexdigest()
    assert witness['sha256']['frontier/bench100.inl']==hashlib.sha256((HERE/'bench100.inl').read_bytes()).hexdigest()
    assert witness['sha256']['asset/wall.glb']==hashlib.sha256((desk/'wall.glb').read_bytes()).hexdigest()
    assert min(z['lower_bound_cm'] for z in witness['sweep'])>2.5
    surface,error=decode(desk)
    shell=solids(surface)
    near={k:v for k,v in shell.items() if min(np.minimum(gxy(v)[3:],[-911,32,88.01])-np.maximum(gxy(v)[:3],[-964,-32,55]))>0}
    fixed=placed(bm.chassis())
    assert not bm.measure(near|fixed)
    supports=[v.min_gap(near['deck'],.2) for k,v in fixed.items()if k.startswith('hanger')]
    assert len(supports)==4 and max(supports)<.001
    results=[]
    for key in (0,5,6,7):
        stock=bm.device(key)
        for j,y in enumerate(bm.Y):
            parts=placed(stock,y)
            corners=np.stack([gxy(v)for v in parts.values()])
            lo=corners[:,:3].min(0);hi=corners[:,3:].max(0)
            assert lo[1]-y>-9.325 and hi[1]-y<9.325 and hi[0]<-936.
            carrier=parts['carrier']
            stop=fixed['stop'+str(j)]
            track=fixed['track'+str(j)]
            assert carrier.min_gap(stop,.2)<.001 and carrier.min_gap(track,.2)<.001
            engaged=gxy(track)[3]-gxy(carrier)[0]-14.
            assert engaged>5.29 and carrier.translate((14.,0.,0.)).min_gap(track,.2)<.001
            broad=np.r_[lo,hi+[14.,0.,0.]]
            for name,v in shell.items():
                b=gxy(v)
                overlap=np.minimum(broad[3:],b[3:])-np.maximum(broad[:3],b[:3])
                assert np.min(overlap)<.00001,(name,broad,b)
            count=0
            for dist in np.arange(0.,14.001,.5):
                moving={n:v.translate((dist,0.,0.))for n,v in parts.items()}
                hit=bm.measure(fixed|moving)
                assert not hit,(key,j,dist,hit)
                count+=1
            results.append(dict(item=key,slot=j,contact=True,engaged=round(engaged,4),poses=count,
                                fullSweepCm=broad.round(4).tolist()))
    return dict(scope=scope_check(surface,shell,runtime),mounts=results,fasteners=supports,tableSurfaces=len(shell),door=witness['sweep'],quantization=error,
                poses=sum(r['poses']for r in results),minNeighbourCm=1.35)
def aisle(info,selection,h):
    assert len(h)==5
    motion=(selection/'WayfarerCargo.cpp').read_text('utf8')
    # Rover and carrier run from z=0 to z=home.Z, then settle vertically.
    # Outside the ship they remain lateral to the K01 and cannot touch this desk.
    assert 'FVector3f::ZeroVector,FVector3f(0,0,Z),FVector3f(0,Home.Y,Z),Home' in motion
    assert 'Quay?.98f:.80f' in motion and 'Swing?1.26f:.95f' in motion
    cargo_min=min([0.]+[spot[2] for spot in h])*100.-95.
    tip=max(v['fullSweepCm'][3] for v in info['mounts'])
    assert cargo_min-tip>68.
    return dict(cargoMinX=cargo_min,extendedMaxX=tip,cartAndCaseMinGapCm=cargo_min-tip,nominalWalkWidthCm=64)
if __name__=='__main__':
    assert re.fullmatch(r'crossing\d{3,4}',sys.argv[1])
    print(json.dumps(verify(OUT/(sys.argv[1]+'-play')/'selection')))
