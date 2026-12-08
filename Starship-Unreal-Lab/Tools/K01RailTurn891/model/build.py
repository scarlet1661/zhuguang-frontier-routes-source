"""Round the change of direction along the three upper edges of the boarding strake."""
from pathlib import Path
import json
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path.insert(0,str(TOOLS))
from K01JambShoe889.model.build import KEY, actual_ring, find_group, prior, site, assembly

BASE='K01JambBlend890'
OUT=TOOLS.parent/'Automation/Evidence'/HERE.parent.name
BREAKS=[141,145,155,162,168,192,200]
LEFT,RIGHT=145,192
STATIONS=[145,148,151,155,158,162,165,168,172,176,180,184,188,192]
BANDS=(0,1,2,6)

def rail_faces(f):
    p=f[:,:,:3]
    return find_group(p,prior.islands(p),lambda lo,hi:abs(lo[0]-125)<.01 and hi[0]>900 and lo[1]>200 and hi[2]<90)

def extract(f,idx,rings):
    # Index the old bands by their actual longitudinal edges, not triangle order.
    result={}
    for i in idx:
        tri=f[i]
        x0,x1=np.round([tri[:,0].min(),tri[:,0].max()]).astype(int)
        if x0 not in rings or x1 not in rings or x0==x1:continue
        corners=[]
        for v in tri:
            x=round(v[0]);d=np.linalg.norm(rings[x]-v[:3],axis=1)
            assert d.min()<.002
            corners.append(int(d.argmin()))
        sides=set(corners)
        band=next(j for j in range(7) if sides=={j,(j+1)%7})
        result.setdefault((x0,x1,band),[]).append((i,corners))
    return result

def main():
    mesh,row,uv=prior.load(BASE,KEY)
    f=np.array(mesh.faces);s=np.array(mesh.slots);idx=rail_faces(f)
    rings={x:actual_ring(f,idx,x) for x in BREAKS}
    bands=extract(f,idx,rings)
    old_x=np.array([145,155,162,168,192])
    removed=[i for (a,b,j),entries in bands.items() if LEFT<=a<b<=RIGHT and j in BANDS for i,corners in entries]
    assert len(removed)==32
    keep=np.ones(len(f),bool);keep[removed]=False
    surf=prior.io.Surface();surf.faces=list(f[keep]);surf.slots=list(s[keep])
    # Cubic Hermite joins both the original elevations and the tangent of the
    # adjacent flat and inclined sections. Include the transverse width and
    # elevation of each arris so both edges of the highlight turn together.
    L=RIGHT-LEFT
    slope0=(rings[145]-rings[141])/4.
    slope1=(rings[200]-rings[192])/8.
    def pos(x,j):
        if j<3:
            t=(x-LEFT)/L;u=1-t
            point=(u*u*(1+2*t)*rings[LEFT][j]+u*u*t*L*slope0[j]+
                   t*t*(3-2*t)*rings[RIGHT][j]-t*t*u*L*slope1[j])
            # Open the inside radius and gently narrow its exposed bevel.
            # The envelope has zero displacement and slope at both ends.
            envelope=16*t*t*u*u
            point[2]+=(2.05 if j==2 else 1.10)*envelope
            if j==1:
                point[1]+=.65*envelope
            return point
        return np.array([np.interp(x,old_x,[rings[k][j,d] for k in old_x]) for d in range(3)])
    def baseline_corner(a,b,j,v,x):
        entries=bands[a,b,j]
        for i,cs in entries:
            for k,c in enumerate(cs):
                if c==v and abs(f[i,k,0]-x)<.002:return f[i,k]
        raise ValueError('No matching material corner')
    def vertex(x,v,j):
        value=pos(x,v)
        left=baseline_corner(141,145,j,v,145)
        right=baseline_corner(192,200,j,v,192)
        if x==LEFT:n=left[3:6]
        elif x==RIGHT:n=right[3:6]
        else:
            a=max(LEFT,x-.01);b=min(RIGHT,x+.01)
            cross=np.cross(pos(b,v)-pos(a,v),pos(x,(j+1)%7)-pos(x,j))
            n=prior.unit(cross)
            if n@left[3:6]<0:n=-n
        # Keep both UV layers registered to the neighboring original bands.
        k=np.clip(np.searchsorted(old_x,x,side='right')-1,0,len(old_x)-2)
        a,b=old_x[k:k+2];t=(x-a)/(b-a)
        ua=baseline_corner(a,b,j,v,a)[6:];ub=baseline_corner(a,b,j,v,b)[6:]
        return np.r_[value,n,ua+(ub-ua)*t]
    for j in BANDS:
        k=(j+1)%7
        a=STATIONS if j<3 else old_x.tolist()
        b=STATIONS if k<3 else old_x.tolist()
        i=m=0
        while i<len(a)-1 or m<len(b)-1:
            # Advance the more finely sampled edge independently. The lower
            # face has its original edge vertices without any T junctions.
            if i<len(a)-1 and (m==len(b)-1 or a[i+1]<=b[m+1]):
                corners=[(a[i],j),(a[i+1],j),(b[m],k)];i+=1
            else:
                corners=[(a[i],j),(b[m+1],k),(b[m],k)];m+=1
            tri=np.array([vertex(x,v,j) for x,v in corners])
            normal=np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3])
            assert np.linalg.norm(normal)>.005
            if normal@tri[:,3:6].mean(0)<0:tri=tri[[0,2,1]]
            mat=s[bands[145,155,j][0][0]]
            surf.add(tri,mat)
    prior.io.HERE=HERE;prior.io.ASSET=row['asset'].split('/Meshes/')[0];prior.io.ORIGINS[KEY]=np.array(row['pivotCm'])
    spec=prior.io.register(KEY,surf,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts={KEY:spec}),indent=2))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'construction.json').write_text(json.dumps(dict(source=BASE,sourceSha=row['sha256'],removed=len(removed),
        added=len(surf.faces)-int(keep.sum()),retained=int(keep.sum()),startCm=LEFT,endCm=RIGHT),indent=2))
if __name__=='__main__':main()
