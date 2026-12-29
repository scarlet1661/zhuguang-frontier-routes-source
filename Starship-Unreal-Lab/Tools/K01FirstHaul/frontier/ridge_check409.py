"""Independent metric checks for the assembled Stone Ridge meshes and approach recordings."""
from pathlib import Path
import hashlib
import json
import sys

fh=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(fh))
from isolate import LAB,OUT
from terrain_survey import meshes,islands
import numpy as np, io, struct,math
from orbit_verify import compile_dump
def body(source):
 a=source.index('struct OrbitPier{')
 b=source.index('// Farwatch. A transfer arc',a)
 c=source.index('struct Lowlands:OrbitPier {',b)
 d=source.index('\n};',c)+3
 return source[a:b]+source[c:d]+'\n'+read(fh/'lookout_dump.inl').split('static void build()')[0]
def wire(m,p):
 code=body(m)+"""
int main(){
 if(fopen_s(&rows,"scan.bin","wb")!=0)return 1;
 """+p+"""
 number(0);return fclose(rows);
}
"""
 f=io.BytesIO(compile_dump(code,seconds=48))
 def u():return struct.unpack('<I',f.read(4))[0]
 groups={}
 while (n:=u()):
  name=f.read(n).decode()
  items=[]
  for k in range(9):
   nv,nf=u(),u()
   v=np.frombuffer(f.read(32*nv),'<f4').reshape(-1,8)
   fi=np.frombuffer(f.read(4*nf),'<u4').reshape(-1,3)
   if not nf:continue
   assert np.isfinite(v).all() and fi.max()<nv
   items.append((k,v,fi))
  groups[name]=items
 assert not f.read()
 return groups
def pts(v):
 return v[:,[2,0,1]]*np.array([[-1.,1.,1.]])
def bounds(z):
 return np.round(np.r_[z.min(0),z.max(0)],4).tolist()

def read(p):
    return p.read_text('utf-8-sig')


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def blocks(group):
    a=np.concatenate([pts(v)[f] for _,v,f in group])
    area2=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
    assert np.isfinite(a).all() and np.all(area2>1.e-8)
    return a


def slab(mesh):
    return np.concatenate([k for m in meshes(mesh) for k in islands(m)])


def measure(edition):
    hang=OUT/('crossing%d-play'%edition)/'selection/WayfarerHangarSigns.cpp'
    src=read(hang)
    ground=LAB/'SourceData/SurfacePorts162/AGP005B'
    sockets=json.loads(read(ground/'base-manifest.json'))['interface_ue_cm']
    pad=ground/'fbx/SM_AGP005B_Floor.fbx'
    slab_v=slab(pad)
    svc=slab(ground/'fbx/SM_AGP005B_ServiceDesk.fbx')
    def bracketed(s):return src.split(s,1)[1].split('};',1)[0]
    ax=np.fromstring(bracketed('int AX[N]={'),sep=',',dtype=int)
    T=np.fromstring(bracketed('int Cutaway[N*N]={'),sep=',',dtype=int).reshape(len(ax),len(ax))*.01
    def span(x,X,y,Y):return T[(ax>=y)&(ax<=Y),:][:,(ax>=x)&(ax<=X)]
    assert len(ax)>500 and np.all(np.diff(ax)>0)
    assert np.allclose(span(-72,72,-64,64),-2.08)
    assert 'if(mine){ridgeDeck();ridgeGallery();}' in src and 'if(mine)ridgeBodies(emit);' in src
    model=wire(src,'{Metal m;Lowlands l(m);l.ridgeDeck();wire("deck",m);} {Metal m;Lowlands l(m);l.ridgeGallery();wire("loft",m);} {Metal m;Lowlands l(m);l.fence(true);wire("rails",m);}')
    deck,loft,rails=map(blocks,[model[k]for k in ('deck','loft','rails')])
    d=deck.reshape(-1,3)
    l=loft.reshape(-1,3)
    r=rails.reshape(-1,3)
    # The source pad includes a 25 cm rim, but the surveyed walkable deck
    # and the collision slab still measure 140 m by 120 m.
    floor=sockets['floorZ']*.01
    lo,hi=[np.array(sockets['hull'+k])*.01 for k in ['Min','Max']]
    assert np.allclose([lo,hi],[[-12.43,-6.419717,-1.635],[10.678,6.419715,4.112862]],atol=2.e-5)
    assert np.allclose(slab_v.max(0),[70.25,60.25,floor])
    assert np.allclose(slab_v.min(0),[-70.25,-60.25,-2.155])
    assert sockets['pad']=={'center':[0,0,-190.5],'half':[7000,6000,25]}
    assert .019<lo[2]-floor<.021
    for u in (0.,-42.):
        k=np.all((deck.max(1)>lo+[u,0.,0.])&(deck.min(1)<hi+[u,0.,0.]),axis=1)
        assert not k.any(), ('equipment in ship box',u,int(k.sum()))
    def portion(v,a,b,dx,dy):
        take=v[(abs(v[:,0]-a)<dx)&(abs(v[:,1]-b)<dy)]
        assert len(take)>0,(a,b)
        return take
    heights=[]
    for x in (-70.56,70.56):
        for y in (-30.7,30.7):
            foot=portion(d,x,y,.421,.786)
            assert foot[:,2].min()<-2.08 and foot[:,2].max()>4.
            heights.append(float(foot[:,2].max()-floor))
    # Check all independent toes at each design joint, including the breaks
    # for the two existing gates. All the shoe bottoms are in the ground.
    toes=0
    for s in (-1.,1.):
        stations=[(10.*i-65.,s*60.535) for i in range(14)]
        stations.extend((s*70.535,10.*i-55.)for i in range(12)if s<0 or abs(10.*i-55.)<=40.)
        for x,y in stations:
            foot=portion(d,x,y,4.999 if abs(y)>60 else .43,.43 if abs(y)>60 else 4.999)
            assert foot[:,2].min()<-2.08 and foot[:,2].max()>=floor-.018,(x,y)
            toes+=1
    # Measure real generated riser faces independently, not a count from
    # parameters. Read the narrow tread noses and both flight directions.
    stair=portion(l,98.83,-20.12,1.34,2.38)
    expected=np.linspace(-2.08+.459,-2.08+17.88,103)
    for step,z in enumerate(expected[1:]):
        sign=1 if (step//17)%2 else -1
        x=98.83+sign*.683
        y=(-17.74 if sign<0 else -22.50)+sign*.28*(step%17+.5)
        face=portion(stair,x,y,.612,.146)
        top=face[np.abs(face[:,2]-z)<1.e-4]
        assert len(top) and np.ptp(top[:,0])>1.19,step
    rail=portion(r,0.,60.,45.,.2)
    height=float(rail[:,2].max()-floor)
    assert 1.90<height<2.
    # Follow the actual 8 m terrain grid. The cap is proud of the high
    # shoulder so its detachable kerb is not buried.
    margin=[]
    for x in range(36,168,8):
        piece=portion(l,x,-157.5,4.,2.4)
        ground_h=span(x-4,x+4,-160,-160).max()
        assert piece[:,2].min()<-2.08
        margin.append(float(piece[:,2].max()-ground_h))
    assert min(margin)>.20 and max(margin)<.45
    roof=portion(d,4.67,12.,1.2,1.47)
    # Cleats are socketed 5 mm into the top cap. Verify both supports meet
    # its actual front/back and side extents independently.
    cap=next(q for m in meshes(ground/'fbx/SM_AGP005B_ServiceDesk.fbx')for q in islands(m)if q[:,2].max()>1.90)
    legs=roof[np.abs(roof[:,2]-roof[:,2].min())<.0001]-[5.2,12.,floor]
    assert np.all(legs>=cap.min(0)-.0001) and np.all(legs<=cap.max(0)+.0001)
    assert legs[:,1].min()<-.28 and legs[:,1].max()>.28
    seat=svc[:,2].max()+floor-roof[:,2].min()
    assert abs(seat-.005)<.0001
    lead=roof[roof[:,0]<4.9]
    assert lead[:,2].min()-floor>2.3
    path=portion(d,-18.,12.,20.,.9)
    assert path[:,2].max()-floor<.028
    return dict(edition=edition,source=digest(hang),floorSource=digest(pad),
                triangles=dict(deck=len(deck),stairsAndBench=len(loft),rail=len(rails)),
                hullM=bounds(np.stack([lo,hi])),deckM=bounds(slab_v),toeSegments=toes,
                padEmbedMm=round((-2.08-slab_v[:,2].min())*1000),boatGapMm=round((lo[2]-floor)*1000),
                fenceM=round(height,4),landingLightsM=np.round(heights,3).tolist(),
                socketMm=round(float(seat*1000)),serviceClearM=round(float(lead[:,2].min()-floor),3),stairs=len(expected)-1,
                riseMm=round(float(np.diff(expected)[0])*1000,2),
                highEdgeCapM=np.round([min(margin),max(margin)],3).tolist())


def trace(samples,high):
    """Map real samples to pad XYZ. A conservative hull box, not the wheel contact solver."""
    rows=[s for s in samples if s['time']>=high-.02 and s['scene'].get('basis')=='mine_surface' and s['sit']]
    hull=json.loads(read(LAB/'SourceData/SurfacePorts162/AGP005B/base-manifest.json'))['interface_ue_cm']
    corners=np.stack(np.meshgrid(*zip(hull['hullMin'],hull['hullMax'])),axis=-1).reshape(-1,3)*.01
    assert len(rows)>50
    worst=math.inf
    touchdown=None
    track=[]
    for i,q in enumerate(rows,1):
        x,y,z=q['xyz']
        centre=np.array([-z-4200,x-4200,y+650])
        fwd=np.array(q['scene']['attitude'])
        assert q['roll']==0 and abs(fwd[1])<.001 and abs(np.linalg.norm(fwd)-1.)<.001
        side=np.array([0,1,0])
        world=corners@np.stack([fwd,side,np.cross(fwd,side)])+centre
        track.append(centre.tolist())
        if world[:,2].min()<5:
            # All mast, shoulder, rail, desk and factory components are
            # outside this centre strip. The nearest inset at y=7.42.
            assert np.abs(world[:,1]).max()<6.43 and -55<world[:,0].min() and world[:,0].max()<-31
            worst=min(worst,world[:,2].min()+1.655)
        if q['dock']=='mine_surface':
            assert q['speed']==0. and not q['move'] and np.allclose(centre,[-42,0,0],rtol=0,atol=.001)
            touchdown=i
            break
    assert touchdown is not None and worst>.018
    t=np.array(track)
    assert t[0,2]>90 and t[0,0]<-290 and np.max(abs(t[:,1]))<.01
    low=t[t[:,2]<40]
    assert len(low)>10 and np.max(np.abs(low[:,0]+42))<.01
    return dict(samples=touchdown,trackBounds=bounds(t),last40MaxOffM=float(np.max(np.abs(low[:,0]+42))),
                minHullToFloorMm=round(float(worst*1000),3),rollDeg=0,
                seconds=round(rows[touchdown-1]['time']-rows[0]['time'],3))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    print(json.dumps(measure(int(sys.argv[1])),indent=2))
