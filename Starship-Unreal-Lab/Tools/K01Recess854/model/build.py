"""Cut a shallow socket into the existing canopy surround and form the bonded metal frame in it.
All dimensions are in ship centimetres. The three original glazing meshes remain the datums.
"""
from pathlib import Path
import json
import sys

import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Flush853.model import build as old

door, io, geom = old.door, old.io, old.aperture
KEY = old.KEY
HOST = ('part_02463', 'batch_010_part_01838','batch_010_part_02242','batch_011_part_02244',
        *(f'batch_013_part_{i:05d}' for i in (2454,2455,2456,2457,2458,2460,2461,2462,2464,2465,2466)))
Y = [0, 165, 205, 242, 267, 290, 305, 340]
AX = [751, 747, 740, 732, 732, 736, 741, 746]
SLOPE = [0, 0, 10, 27, 46, 65, 82, 90]
KNOT = [-6, 0, 1.4, 3.6, 9, 32, 50, 73, 83]
DEPTH = [0, 0, 2.3, 6.4, 7.2, 7.2, 5, 0, 0]
OUTPUT = TOOLS.parent/'Automation/Evidence/K01Recess854/review'

def datum(y):
    theta = np.radians(np.interp(abs(y), Y, SLOPE))
    return np.array([0., np.sign(y)*np.sin(theta), np.cos(theta)])

def pushed(p):
    x, y, z = p
    t = x - np.interp(abs(y), Y, AX)
    weight = np.interp(z, [172, 185, 198], [0., .72, 1.])
    # The rear of the opaque reveal is reformable. Pin its glazing-side edge,
    # including the backing lip under the central eye rays.
    central=np.interp(abs(y),[145.,186.],[1.,0.])
    fade=1.-central*np.interp(t,[30.,41.],[0.,1.])
    return p - datum(y)*np.interp(t,KNOT,DEPTH)*weight*fade

def split_all(polys, values):
    return [piece for p in polys for piece in geom_split(p,values(p)) if piece is not None]

geom_split = old.canopy.canopy.split

def pocket(mesh):
    result = io.Surface()
    count = 0
    for face, slot in zip(mesh.faces,mesh.slots):
        if face[:,0].max() <= 726 or face[:,0].min() >= 835 or face[:,2].max() <= 172:
            result.faces.append(face); result.slots.append(slot)
            continue
        polys = [face]
        for y in sorted({k*s for k in Y[:-1] for s in (-1,1)}):
            polys = split_all(polys, lambda p: p[:,1]-y)
        pieces=[]
        for p in polys:
            distance = lambda a: a[:,0]-np.interp(abs(a[:,1]),Y,AX)
            cuts=[p]
            if distance(p).min()<73 and distance(p).max()>0:
                for t in sorted({*KNOT[1:-1],30.,41.}):
                    cuts=split_all(cuts,lambda a:distance(a)-t)
                for z in (172,185,198):
                    cuts=split_all(cuts,lambda a:a[:,2]-z)
            pieces.extend(cuts)
        changed=False
        for poly in pieces:
            if any(np.linalg.norm(pushed(p[:3])-p[:3])>1e-6 for p in poly):
                changed=True;break
        if not changed:
            result.faces.append(face);result.slots.append(slot)
            continue
        count+=1
        for poly in pieces:
            q=poly.copy()
            for k,p in enumerate(poly):
                if 0 < p[0]-np.interp(abs(p[1]),Y,AX) < 73 and p[2]>172:
                    # Transform shading normals using the local deformation gradient.
                    local=p[:3]*.99999+poly[:,:3].mean(0)*.00001
                    J=np.column_stack([(pushed(local+e)-pushed(local-e))/.002 for e in np.eye(3)*.001])
                    v=np.linalg.solve(J.T,p[3:6])
                    q[k,3:6]=v/max(1.e-10,np.linalg.norm(v))
                q[k,:3]=pushed(p[:3])
            result.add(q,slot)
    return result,count

def frame_sections(rings, support, lining):
    pts=rings[:,12,:]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    samples=np.unique(np.r_[arc,np.arange(0.,arc[-1],4.)])
    sections=[]
    for a in samples:
        points=np.array([[np.interp(a,arc,rings[:,i,j]) for j in range(3)] for i in (12,15)])
        ref,glass=points
        x0=float(np.interp(abs(ref[1]),Y,AX))
        n=datum(ref[1])
        def face_at(x):
            p=ref.copy();p[0]=x
            loc=support.ray_cast(Vector(p+42*n),Vector(-n),85.)[0]
            if loc is None:raise ValueError((a,x,p))
            return np.array(loc)
        # A single cross section sweeps the roof and turns down each rear jamb.
        # Metal occupies the floor of the rebate; the white turned shell edge is outside it.
        outer=face_at(x0)
        behind=face_at(x0-5)
        slope=np.clip((outer-behind)@n/5.,-.46,.10)
        span=glass[0]-x0
        end=(glass-outer)@n
        weight=np.interp(min(a,arc[-1]-a),[0,6,16],[0,.6,1])
        profile=[(-5,-1.0),(-3,.16),(-1,.22),(0,.05),(1.1,-1.6),
                 (2.7,-4.25),(3.5,-4.7),(5.5,-4.7),(7.2,-3.45),(8.6,-3.05)]
        start=profile[-1][0]
        lip=profile[-1][1]+slope*start
        curve=[]
        for t,depth in profile:
            p=outer.copy();p[0]+=t
            curve.append(p+n*(slope*t+depth))
        for f in (.28,.56,.78,.90,.955,.98,1.):
            t=start+(span-start)*f
            p=outer.copy();p[0]+=t
            # Bring the seal onto the actual glass crown while letting the broad metal
            # face show before the tighter forward bend. Keep the original inner edge.
            p+=f*(glass-outer-n*end-np.array([span,0,0]))
            final=lip+(end-lip)*(.32*f+.68*f*f)+1.45*np.sin(f*np.pi)
            curve.append(p+n*final)
        curve.extend([glass-n*1.2,outer-n*5])
        # Jamb feet run underneath the existing lower sill at each end of the sweep.
        curve=np.array(curve)-(1-weight)*n*5.4
        sections.append(curve)
    metal,seal,paint=door.frame.PRESS,door.frame.SEAL,door.frame.base.PAINT
    palette=[paint]*4+[seal]*4+[metal]*7+[seal]*3+[paint]
    assert len(palette)==len(sections[0])
    # The liner has an asymmetric folded end above each front mullion. Cover its
    # outside face with the metal land. Keep the roof-side lip and the pilot-side
    # liner intact. Sample the whole metal face, not only its boundary vertices.
    dense=[]; bands=[]
    for j,slot in enumerate(palette):
        steps=2 if 9<=j<=16 else 1
        for t in np.arange(steps)/steps:
            dense.append((1-t)*np.asarray(sections)[:,j]+t*np.asarray(sections)[:,(j+1)%len(palette)])
            bands.append(slot)
    grid=np.stack(dense,axis=1)
    lifts=np.zeros(grid.shape[:2])
    for i,section in enumerate(grid):
        for j,p in enumerate(section):
            if not (8<=j<len(bands)-2 and 125<abs(p[1])<254):continue
            n=datum(p[1])
            hit=lining.ray_cast(Vector(p+n*24.),Vector(-n),50.)[0]
            if hit is not None:
                lifts[i,j]=np.clip((np.array(hit)-p)@n+1.1,0.,3.25)
    # A sloping envelope wraps the joint instead of embossing the silhouette
    # of the backing plate. Bound it to the metal strip, preserving the white lip.
    for j in range(8,len(bands)-2):
        lifts[:,j]=np.maximum(0.,np.max(lifts[:,j,None]-.37*abs(samples[:,None]-samples[None,:]),axis=0))
    for i,section in enumerate(grid):
        arc2=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(section,axis=0),axis=1))]
        fair=np.max(lifts[i,:,None]-.57*abs(arc2[:,None]-arc2[None,:]),axis=0)
        for j in range(8,len(bands)-1):
            weight=np.clip((arc2[j]-arc2[7])/4.,0.,1.)
            section[j]+=datum(section[j,1])*weight*max(0.,fair[j])
    return grid,bands


def formed_frame(rings, support, lining):
    grid,bands=frame_sections(rings,support,lining)
    frame=door.frame.Windshield()
    frame.formed_sweep(grid,bands,1)
    return frame.mesh

def remove_original_sills(shell):
    # Both window carriers are disconnected pressings, exported in feature order.
    # Select each connected component from its metal faces and verify its full bounds.
    pos=np.asarray(shell.faces)[:,:,:3]
    groups=list(range(len(pos)))
    visited={}
    def root(i):
        while i!=groups[i]:
            groups[i]=groups[groups[i]]
            i=groups[i]
        return i
    for i,face in enumerate(np.rint(pos*100).astype(np.int64)):
        for xyz in face:
            v=tuple(xyz)
            if v in visited:groups[root(i)]=root(visited[v])
            else:visited[v]=i
    labels=np.array([root(i) for i in range(len(pos))])
    chosen=set()
    for side in (-1,1):
        mask=((np.array(shell.slots)==door.frame.PRESS)&(pos[:,:,1].mean(1)*side>278)&
              (abs(pos[:,:,0].mean(1)-845)<5)&(pos[:,:,2].mean(1)<150))
        ids=np.unique(labels[mask])
        assert len(ids)==1,(side,ids)
        members=pos[labels==ids[0]]
        assert abs(members[:,:,0].min()-758)<.1 and 907<members[:,:,0].max()<909
        chosen.add(ids[0])
    keep=~np.isin(labels,list(chosen))
    shell.faces=[f for f,k in zip(shell.faces,keep) if k]
    shell.slots=[s for s,k in zip(shell.slots,keep) if k]
    return int((~keep).sum())

def sill_sections(scene,shell):
    # Follow the actual lower glass boundary. The former strip followed the old
    # sloping cheek, up to 25 cm below this opening after the MAIN851 glazing change.
    opaque=geom.tre([v for k,v in scene.items() if k not in geom.pane and k!=KEY]
                    +[np.asarray(shell.faces)[:,:,:3]])
    metal,seal,paint=door.frame.PRESS,door.frame.SEAL,door.frame.base.PAINT
    for sign,key in ((1,'part_01821'),(-1,'part_01823')):
        p=scene[key];a=p.reshape(-1,3);b=np.roll(p,1,axis=1).reshape(-1,3)
        def edge(x):
            x=np.clip(x,789.,903.)
            take=(a[:,0]-x)*(b[:,0]-x)<0
            pts=a[take]+(b[take]-a[take])*((x-a[take,0])/(b[take,0]-a[take,0]))[:,None]
            return pts[:,2].min()
        rings=[]
        for x in np.unique(np.r_[np.arange(738.,905.,2),789.,904.,905.,906.]):
            z=edge(x)+min(0.,x-789.)*.016-max(0.,x-903.)*.7
            width=np.interp(x,[738,751,788,822,878,898,906],[5,13,14,14,12,10,6])
            blend=np.interp(x,[738,747,754,894,902,906],[-2.8,-.4,1.,1.,.12,-3.4])
            ring=[]
            for fraction,raise_cm in [(1.05,-.9),(1.,.05),(.93,.47),(.77,.71),(.40,.86),
                                      (.17,.78),(.07,.57),(0.,.32),(-.06,-.12),(.2,-1.7),(1.,-2.)]:
                zz=z-width*fraction
                # A lateral ray can go through a butt joint into the cabin. Reconstruct
                # that millimetric strip from adjacent outer skin, never from the far wall.
                guide=np.interp(x,[738,755,789,810,845,885,906],[311,307,300,298,293,289,286])
                values=[]
                for dx in (0.,-.6,.6,-1.4,1.4):
                    h=opaque.ray_cast(Vector((x+dx,sign*355,zz)),Vector((0,-sign,0)),110)[0]
                    if h is not None and abs(abs(h.y)-guide)<17:values.append(abs(h.y))
                if values:
                    surface=float(np.median(values))
                else:
                    assert x>=902,(sign,x,zz)
                    surface=guide-np.interp(fraction,[-.06,.5,1.05],[12.,2.,0.])
                yy=surface+raise_cm+blend
                ring.append((x,sign*yy,zz))
            rings.append(ring)
        yield np.asarray(rings),[paint,metal,metal,metal,metal,metal,seal,seal,seal,paint,paint],sign


def fit_lower_frame(scene,shell):
    for rings,slots,sign in sill_sections(scene,shell):
        part=door.frame.Windshield()
        part.formed_sweep(rings,slots,sign)
        shell.faces.extend(part.mesh.faces);shell.slots.extend(part.mesh.slots)

def save(key,mesh,row,uv):
    # Drop zero-length edges introduced exactly at cuts on an existing triangle edge.
    xyz=np.asarray(mesh.faces)[:,:,:3]
    keep=np.min(np.max(abs(xyz-np.roll(xyz,1,axis=1)),axis=2),axis=1)>.0004
    mesh.faces=[f for f,k in zip(mesh.faces,keep) if k]
    mesh.slots=[s for s,k in zip(mesh.slots,keep) if k]
    io.ORIGINS[key]=np.array(row['pivotCm'])
    io.ASSET=row['asset'].rsplit('/Meshes/',1)[0]
    io.HERE=HERE
    return io.register(key,mesh,row['slotAssets'],uv,row['sha256'],dict(sourcePivotCm=row['pivotCm']))

def main():
    scene,shell,row,uv,rings,_,_=old.context()
    support=geom.tre([v for k,v in scene.items() if k!=KEY and k not in geom.pane])
    lining=geom.tre([scene[f'part_{i:05d}'] for i in (2242,2244)])
    frame=formed_frame(rings,support,lining)
    counts={}
    parts={}
    for key in HOST:
        # Host meshes keep the original ship-space pivot.
        pivot=geom.rows[key[-10:]]['origin']
        folder=old.prior if (old.prior/(key+'.fbx')).is_file() else TOOLS/'K01Canopy851/model'
        mesh,part,channels,_=door.load_mesh(folder,key,np.array(pivot))
        mesh,counts[key]=pocket(mesh)
        assert counts[key]>0,key
        parts[key]=save(key,mesh,part,channels)
    counts['formerSillTriangles']=remove_original_sills(shell)
    shell,counts[KEY]=pocket(shell)
    fit_lower_frame(scene,shell)
    shell.faces.extend(frame.faces);shell.slots.extend(frame.slots)
    baseline=json.loads((TOOLS/'K01Flush853/model/manifest.json').read_bytes())['parts'][KEY]
    parts[KEY]=save(KEY,shell,baseline,uv)
    from K01Recess854.model.return_liner import trim_upper_return
    parts['part_02241']=trim_upper_return()
    OUTPUT.mkdir(parents=True,exist_ok=True)
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts,changedSourceFaces=counts),indent=2),encoding='utf8')
    print('Recess854',counts,flush=True)

if __name__=='__main__':main()

