"""A single folded belly pan with buried scarf ends and a wide flat central land."""
import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Keel927 import site
from Exterior748.model import norm
from K01FourGear918 import sweep

# Ship centimetres, aft to fore. At the two forward wells the skin pulls inward.
WIDTH=[(-1134,82),(-1100,103),(-986,136),(-725,162),(-340,162),(90,150),
       (310,133),(455,100),(490,88),(640,88),(715,95),(823,82),(940,55),(992,37)]
DEPTH=[(-1134,-1.5),(-1108,3),(-1050,11),(-981,20),(-750,20),(-330,20),
       (300,19),(480,15),(670,15),(820,13),(920,10),(966,4),(992,-1.5)]
HALF=[.50,.536,.57,.616,.66,.71,.91,.962,1.]
RATIOS=np.array([-u for u in HALF[::-1]]+[0.]+HALF)
def smooth_profile(x,keys):
    a,b=np.array(keys).T
    return np.average(np.interp(x+np.array([-8,-4,0,4,8]),a,b),weights=[1,4,6,4,1])
def contour(meshes,trees):
    shell={n:t for n,t in trees.items() if n in ['part_02484','part_02460','SM_K01_ForwardShell829']}
    skirt=site.underside
    def floor(x,y):
        z=skirt(shell,x,y)
        if z is None:raise ValueError(('unbacked station',x,y))
        return z[0]
    stations=np.unique(np.r_[np.arange(-1134,993,8),[x for x,v in WIDTH+DEPTH],992])
    rings=[]
    for x in stations:
        w=smooth_profile(x,WIDTH)
        depth=smooth_profile(x,DEPTH)
        # Bridge shallow seams in the backing. The ground clearance is set by the old keel.
        bed=np.mean([floor(x,y*w) for y in (-.5,0,.5)])
        land=max(-79.98,bed-depth)
        row=[]
        for u in RATIOS:
            a=abs(u); y=u*w
            outer=floor(x,np.sign(u or 1)*w)
            foot=max(land,min(bed,outer)-20.)
            # Press the land edge into the pan, then return to the inclined shoulder.
            # Wind the pressing out at each scarf end as its available depth goes to zero.
            rise=outer-foot
            press=min(6.2,max(0.,min(outer,bed)-foot)*.68)
            z=np.interp(a,[0,*HALF],[foot,foot,foot+.13*press,foot+press,
                    foot+press,foot+.24*press,foot+.19*rise,foot+.86*rise,outer-.75,outer+6.8])
            row.append([x,y,z])
        rings.append(row)
    p=np.array(rings)
    # Root and top returns lie inside the host, clear of the exterior opening at the four wells.
    top=p[:,-1::-1].copy()
    for i,x in enumerate(stations):
        for pt in top[i]:pt[2]=max(floor(x,pt[1])+8.,p[i,:,2].max()+3.5)
    closed=np.concatenate([p,top],axis=1)
    # Keep a section only where the surface departs from a straight loft.
    keep={0,len(stations)-1}
    def simplify(lo,hi):
        if hi<=lo+1:return
        u=(stations[lo+1:hi]-stations[lo])/(stations[hi]-stations[lo])
        interp=closed[lo]+u[:,None,None]*(closed[hi]-closed[lo])
        deviation=np.linalg.norm(closed[lo+1:hi]-interp,axis=2).max(axis=1)
        peak=int(np.argmax(deviation))
        if deviation[peak]>.12:
            mid=lo+1+peak;keep.add(mid);simplify(lo,mid);simplify(mid,hi)
    simplify(0,len(stations)-1)
    chosen=sorted(keep)
    return stations[chosen],closed[chosen],p[chosen]

def original_slot(mid):
    if mid<.536:return 1
    if .66<=mid<.962:return 2
    return 0

def build(section_mesh=contour, ratios=RATIOS, section_slot=original_slot, out=None, normal_limit=.981):
    meshes,trees,row=site.sources()
    m,pivot=meshes['part_02483']
    xs,rings,visible=section_mesh(meshes,trees)
    n,cols,_=rings.shape
    tris=[];sections=[]
    for i in range(n-1):
        for j in range(cols):
            k=(j+1)%cols
            a,b,c,d=(i*cols+j,i*cols+k,(i+1)*cols+k,(i+1)*cols+j)
            tris.extend([(a,b,c),(a,c,d)])
            sections.extend([j,j])
    for i,flip in [(0,True),(n-1,False)]:
        for j in range(len(ratios)-1):
            a=i*cols+j;b=a+1;c=i*cols+cols-2-j;d=c+1
            tris.extend([(a,c,b),(a,d,c)] if flip else [(a,b,c),(a,c,d)])
            sections.extend([cols+i,cols+i])
    pts=rings.reshape(-1,3); ids=np.array(tris); f=pts[ids];cross=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
    assert (np.linalg.norm(cross,axis=1)>.0001).all() and cross[2*5,2]<0
    ns=norm(cross)
    buckets={}
    for face,t in enumerate(ids):
        for v in t:buckets.setdefault(v,[]).append(face)
    surface=site.io.Surface()
    for i,t in enumerate(ids):
        normals=[]
        for v in t:
            others=np.array(buckets[v]); others=others[ns[others]@ns[i]>normal_limit]
            normals.append(norm(cross[others].sum(axis=0)))
        uv=f[i][:,[0,1]]/115.
        j=sections[i]
        slot=section_slot(abs((ratios[j]+ratios[j+1])*.5)) if j<len(ratios)-1 else 0
        surface.add(np.column_stack((f[i],normals,uv,uv)),slot)
    out=out or site.OUT/'model';out.mkdir(parents=True,exist_ok=True)
    io=site.io;io.HERE=out;io.ASSET='/Game/Wayfarer';io.ORIGINS[site.KEY]=pivot
    mats=dict(row['slotAssets']);mats['K01_Graphite']=site.read(site.LAB/'Tools/K01TransomLocks921/model/manifest.json')['parts']['part_02484']['slotAssets']['K01_Graphite']
    mats['K01_SkirtMetal']='/Game/K01ShellMatch830/Materials/MI_K01_SkirtMetal'
    updated=io.register(site.KEY,surface,mats,list(m['UV']),row['sha256'],dict(sourcePivotCm=pivot.tolist()))
    assert row['asset']==updated['asset']
    (out/'manifest.json').write_text(json.dumps({'parts':{site.KEY:updated}},indent=2),'utf8')
    # Verify the exported mesh, including all four moving outfits across the entire travel.
    new=site.src.batch_models(out/updated['fbx'],{site.KEY})[site.KEY]
    world=new['V']*[100,-100,100]+pivot
    t=world[new['corners'][site.src.triangles(new)]]
    tree=site.BVHTree.FromPolygons(world.tolist(),new['corners'][site.src.triangles(new)].tolist(),all_triangles=True)
    assert abs(t[:,:,2].min()+79.98)<.01
    distances={}
    gear=sweep.fit.gear()
    for rear,(x,y) in enumerate((sweep.fit.FORE,sweep.fit.REAR)):
        for side in (-1,1):
            least=float('inf'); hits=0
            for step in range(201):
                poses=sweep.rear_pose(step/200) if rear else sweep.fit.doors.sample.motion(step/200)
                for name,a in gear.items():
                    if step and name=='Mount':continue
                    rot,pos=poses[name]
                    b=(a@rot.T+pos-[561,180,0])*[1,side,1]+[x,side*y,-57 if rear else 0]
                    xmin,xmax=b[:,:,0].min(),b[:,:,0].max()
                    mask=(xs>=xs[max(0,xs.searchsorted(xmin)-1)])&(xs<=xs[min(len(xs)-1,xs.searchsorted(xmax))])
                    gap=np.min(abs(b[:,:,1]))-np.max(np.abs(visible[mask,:,1]))
                    least=min(least,gap)
                    if gap<=0:hits+=len(sweep.fit.stock.tree(b).overlap(tree))
            distances[('aft' if rear else 'fore')+('-port' if side<0 else '-starboard')]=dict(lateralGapLowerBoundCm=round(float(least),3),triangleIntersections=hits)
    assert all(r['triangleIntersections']==0 and r['lateralGapLowerBoundCm']>0 for r in distances.values())
    stats=dict(sourceSha256=row['sha256'],triangles=len(t),stations=len(xs),groundClearanceCm=round(float(t[:,:,2].min()+163.5),3),
               originalGroundClearanceCm=round(float((m['V'][:,2]*100+pivot[2]).min()+163.5),3),sweepSamplesPerFoot=201,gear=distances,
               lengthCm=float(xs[-1]-xs[0]),maximumWidthCm=round(float(np.ptp(visible[:,:,1])),3))
    (out/'geometry.json').write_text(json.dumps(stats,indent=2),'utf8')
    print(json.dumps(stats),flush=True)
if __name__=='__main__':build()

