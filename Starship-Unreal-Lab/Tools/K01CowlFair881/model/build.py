"""Replace the pinched three-way patch with one tangent-matched ivory skin."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from surface import BASE,BODY,OUT,RIGHT,UP,SCALE,DIRECTION,prior,ease,project,world,sample
from K01EngineShell872.model.build import divide

CENTER=np.array([257.,261.])
RADII=np.array([59.,33.])
COUNT=20
ANG=np.arange(COUNT)*2*np.pi/COUNT
BOUND=CENTER+RADII*np.column_stack((np.cos(ANG),np.sin(ANG)))
EDGES=np.roll(BOUND,-1,axis=0)-BOUND
NORM=np.column_stack((-EDGES[:,1],EDGES[:,0]))/np.linalg.norm(EDGES,axis=1)[:,None]

def cage(p):
    return (p-CENTER)/RADII

def build():
    mesh,spec,uv=prior.load(BASE,BODY);f=np.array(mesh.faces);slots=np.array(mesh.slots)
    ivory=list(spec['slotAssets']).index('K01_Ivory')
    tree=prior.tree(f);q=project(f[:,:,:3]);out=prior.io.Surface()
    # Fit depths and normals of the actual visible paint across the pinch.
    # Using the measured neighbouring normals keeps this small repair in
    # the shading field of the cast frame and its hood.
    u0,v0=175.,202.;step=2.
    table=np.empty((87,63,4))
    for u,v in np.ndindex(table.shape[:2]):
        row,i=sample(tree,f,u0+step*u,v0+step*v)
        table[u,v]=np.r_[project(row[:3])[2],row[3:6]]
    def filtered(values,sigma):
        coords=np.arange(-14,15);kernel=np.exp(-.5*(coords*step/sigma)**2);kernel/=kernel.sum()
        res=values
        for ax in (0,1):
            pad=[(0,0)]*res.ndim;pad[ax]=(14,14)
            extended=np.pad(res,pad,mode='edge');mixed=np.zeros_like(res)
            for j,k in enumerate(kernel):
                sl=[slice(None)]*res.ndim;sl[ax]=slice(j,j+res.shape[ax])
                mixed+=k*extended[tuple(sl)]
            res=mixed
        return res
    smooth=filtered(table,10.5)
    def field(xy):
        q=(xy-[u0,v0])/step
        i,j=np.floor(q).astype(int);u,v=q-[i,j]
        return (1.-u)*((1.-v)*smooth[i,j]+v*smooth[i,j+1])+u*((1.-v)*smooth[i+1,j]+v*smooth[i+1,j+1])
    def amount(xy):
        r=np.linalg.norm(cage(xy),axis=-1)
        return ease((.973-r)/.59)
    def get(xy):
        row,i=sample(tree,f,*xy);h=project(row[:3])[2];alpha=amount(xy)
        target=field(xy)
        return h+alpha*(target[0]-h)*.81,row,i

    low=BOUND.min(0);high=BOUND.max(0);proj=q[:,:,:2]
    use=(slots==ivory)&(proj.max(1)>=low).all(1)&(proj.min(1)<=high).all(1)&(q[:,:,2].min(1)<26)&(q[:,:,2].max(1)>-14)
    untouched=~use
    out.faces=list(f[untouched]);out.slots=list(slots[untouched])
    breakpoints=[set([0.,1.]) for _ in range(COUNT)]
    trimmed=0
    for i in np.flatnonzero(use):
        poly=f[i];outside=[]
        for k,n in enumerate(NORM):
            ds=(project(poly[:,:3])[:,:2]-BOUND[k])@n
            poly,piece=divide(poly,ds)
            if piece is not None:outside.append(piece)
            if poly is None:break
        if poly is None:
            out.add(f[i],ivory);continue
        xyh=project(poly[:,:3]);mid=xyh.mean(0)
        hit=sample(tree,f,*mid[:2])[0]
        delta=float(project(hit[:3])[2]-mid[2])
        normal=np.cross(f[i,1,:3]-f[i,0,:3],f[i,2,:3]-f[i,0,:3])
        # Retain the back of the formed metal and the recessed surfaces.
        if delta>3.0 or (np.dot(normal,DIRECTION)<0 and delta>.08):
            out.add(f[i],ivory);continue
        trimmed+=1
        for piece in outside:out.add(piece,ivory)
        for pt in xyh[:,:2]:
            ds=np.sum((pt-BOUND)*NORM,axis=1)
            for k in np.flatnonzero(abs(ds)<.002):
                t=np.dot(pt-BOUND[k],EDGES[k])/np.dot(EDGES[k],EDGES[k])
                breakpoints[k].add(round(float(np.clip(t,0,1)),6))

    # Every intersection of an original triangle with the boundary is a ring
    # vertex. Between intersections the original edge and replacement coincide.
    rim=[]
    for k in range(COUNT):
        ts=sorted(breakpoints[k]|set(np.linspace(0,1,6)))
        prev=-1.
        for t in ts:
            if t>=.99999 or abs(t-prev)<.0001:continue
            rim.append(BOUND[k]+t*EDGES[k]);prev=t
    rim=np.asarray(rim)
    def vertex(xy):
        H,row,i=get(xy);w=amount(xy)
        if w>0:
            row[3:6]=prior.unit((1.-w)*row[3:6]+w*prior.unit(field(xy)[1:]))
        row[:3]=world(*xy,H)
        return row
    # Rings become coarser towards the centre. The perimeter retains every
    # native split point while the middle stays economical.
    rings=[]
    for t in [1.008,.992,*np.linspace(1.,0.,12)[1:-1]]:
        # Lap the outermost fraction of a millimetre behind the original skin.
        # FBX float quantization otherwise leaves rays exactly on the cut
        # passing between independently tessellated, nominally coincident edges.
        if t>.99:xy=CENTER+t*(rim-CENTER)
        else:
            ang=np.linspace(0.,2*np.pi,max(12,int(88*t)),endpoint=False)
            xy=CENTER+t*RADII*np.column_stack((np.cos(ang),np.sin(ang)))
        verts=np.array([vertex(p) for p in xy])
        if t>1.:verts[:,:3]-=.065*DIRECTION
        angles=np.mod(np.arctan2(cage(xy)[:,1],cage(xy)[:,0]),2*np.pi)
        order=np.argsort(angles);rings.append((angles[order],verts[order]))
    for (a,A),(b,B) in zip(rings,rings[1:]):
        i=j=0
        while i<len(a) or j<len(b):
            nexta=a[i+1] if i+1<len(a) else (2*np.pi if i<len(a) else np.inf)
            nextb=b[j+1] if j+1<len(b) else (2*np.pi if j<len(b) else np.inf)
            if nexta<=nextb:
                out.add([A[i%len(a)],A[(i+1)%len(a)],B[j%len(b)]],ivory);i+=1
            else:
                out.add([A[i%len(a)],B[(j+1)%len(b)],B[j%len(b)]],ivory);j+=1
    end=vertex(CENTER);a,V=rings[-1]
    for i in range(len(V)):out.add([V[i],V[(i+1)%len(V)],end],ivory)
    prior.io.HERE=HERE;prior.io.ASSET=spec['asset'].split('/Meshes/')[0];prior.io.ORIGINS[BODY]=np.array(spec['pivotCm'])
    row=prior.io.register(BODY,out,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps({'parts':{BODY:row}},indent=2))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'local-form.json').write_text(json.dumps(dict(clayClip=[202,225,113,61],centerPx=CENTER.tolist(),
         patchWidthCm=2*RADII[0]*SCALE,patchHeightCm=2*RADII[1]*SCALE,
         trimmedFaces=trimmed,joinedRimVertices=len(rim),side='boarding',triangles=row['triangles']),indent=2))
    print('Rebuilt faces',trimmed,'edge stations',len(rim),'final triangles',row['triangles'],flush=True)
if __name__=='__main__':build()
