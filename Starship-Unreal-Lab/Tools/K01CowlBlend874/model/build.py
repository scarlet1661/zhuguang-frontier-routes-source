"""Fair a bounded strip of the MAIN873 nozzle brow into the upper louver jamb."""
from pathlib import Path
import sys
import json
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from K01EngineShell872.model.build import divide, unit
from K01ShoulderJoint871.model.build import load, tree, io

BASE = 'K01EngineReturn873'
BODY = 'part_02484'
X0, X1 = -995., -725.
WHITE = ('K01_Ivory','K01_PanelPaint')
FRAME = 'K01_SageFrame'
OUT = HERE.parents[2]/'Automation/Evidence'/HERE.parent.name

def bounds(x):
    return 286.-.06*(x+730), 392.-.26*(x+730)

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*t*(10+t*(-15+6*t))

def blur(data,sigma,axis):
    radius=int(3*sigma)
    offsets=np.arange(-radius,radius+1)
    weights=np.exp(-.5*(offsets/sigma)**2)
    weights/=weights.sum()
    def row(values):
        padded=np.pad(values,radius,mode='reflect',reflect_type='odd')
        return np.convolve(padded,weights,mode='valid')
    return np.apply_along_axis(row,axis,data)

def make_side(sources,side,jamb,shoulder):
    keys=(BODY,jamb,shoulder)
    def coords(t):
        return t[...,0],side*t[...,1]-t[...,2],side*t[...,1]+t[...,2]
    def planes(t):
        x,v,h=coords(t);v0,v1=bounds(x)
        return (x-X0,X1-x,v-v0,v1-v,h-(755.-.10*(x+730)))
    def eligible(f):
        return np.logical_and.reduce([d.max(axis=1)>-.001 for d in planes(f)])

    outer=[]; tags=[]
    for k in keys:
        mesh,spec,_=sources[k]
        f=np.array(mesh.faces);slots=np.array(list(spec['slotAssets']))[mesh.slots]
        use=eligible(f)&np.isin(slots,(*WHITE,FRAME))
        outer.extend(f[use]);tags.extend(slots[use])
    bvh=tree(np.array(outer))

    def sample(x,v):
        p,_,i,_=bvh.ray_cast((x,side*(740+v/2),740-v/2),(0,-side,-1))
        if i is None:
            raise ValueError(('missing painted skin',side,x,v))
        return side*p.y+p.z,tags[i]

    # Parameterize along the diagonal of the rolled sheet so each section is
    # single-valued even where it becomes a vertical wall.
    xs=np.linspace(X0,X1,155)
    ts=np.linspace(0.,1.,91)
    raw=np.array([[sample(x,a+t*(b-a))[0] for t in ts] for x,(a,b) in zip(xs,zip(*bounds(xs)))])
    # The former outboard plane reverses its longitudinal slope at the jamb.
    # Sweep one radius between the crown and the lip, and carry its tangent
    # down the receiving wall instead of pinning a bulging lower silhouette.
    va,vb=bounds(xs)
    outer_y=(raw[:,-1]+vb)*.5
    aft_slope=(outer_y[8]-outer_y[0])/(xs[8]-xs[0])
    fore_slope=(outer_y[-1]-outer_y[-9])/(xs[-1]-xs[-9])
    def rolled_min(a,b,width):
        return np.minimum(a,b) - np.maximum(width-np.abs(a-b),0.)**2/(4.*width)
    fy=rolled_min(outer_y[0]+aft_slope*(xs-X0), outer_y[-1]+fore_slope*(xs-X1),38.)
    crown=blur(raw[:,0],16.,0)
    # These two slopes are measured on the continuous top skin. Exclude the
    # old chamfer in choosing the incoming roof tangent.
    pitch=blur(np.clip((raw[:,7]-raw[:,0])/((vb-va)*ts[7]),.12,.6),17.,0)
    def design(x,v):
        base=np.interp(x,xs,crown)
        top=base+(v-bounds(x)[0])*np.interp(x,xs,pitch)
        side_h=2*np.interp(x,xs,fy)-v
        return rolled_min(top,side_h,43.)
    def influence(x,v):
        a,b=bounds(x)
        return smooth(np.minimum(x-X0,X1-x)/62.)*smooth((v-a)/37.)*smooth((b+103.-v)/103.)
    def wall_offset(x,v):
        old=2*np.interp(x,xs,outer_y)-v
        return influence(x,v)*(design(x,v)-old)
    def height(x,v):
        h=sample(x,v)[0]
        return h+influence(x,v)*(design(x,v)-h)

    def paint_v(x):
        lo,hi=bounds(x)
        for _ in range(22):
            v=(lo+hi)/2
            if sample(x,v)[1]==FRAME: hi=v
            else: lo=v
        return (lo+hi)/2
    left,right=paint_v(X0),paint_v(X1)
    slopes=(np.clip((paint_v(X0+3)-left)/3.,-.5,.15),np.clip((right-paint_v(X1-3))/3.,-.55,.05))
    def seam(x):
        t=(x-X0)/(X1-X0)
        return ((1+2*t)*(1-t)**2*left+t*t*(3-2*t)*right
                +(X1-X0)*t*(1-t)*((1-t)*slopes[0]-t*slopes[1]))

    for k in keys:
        mesh,spec,uv=sources[k];f=np.asarray(mesh.faces);slots=list(spec['slotAssets'])
        mask=eligible(f)&np.isin(np.array(slots)[mesh.slots],(*WHITE,FRAME))
        out=io.Surface()
        for tr,slot,cut in zip(mesh.faces,mesh.slots,mask):
            if not cut: out.add(tr,slot);continue
            poly=tr
            for j in range(5):
                poly,other=divide(poly,planes(poly)[j])
                if other is not None: out.add(other,slot)
                if poly is None: break
        sources[k]=(out,spec,uv)

    # Carry the end of the roll into the top portion of the vertical jamb.
    # The actual louver mouth and its recessed faces keep their existing contour.
    # Split long casting triangles before deformation for matching edge stations.
    def extra_planes(t):
        x,v,h=coords(t);a,b=bounds(x)
        return (x-X0,X1-x,v-b,b+103.-v,h-(720.-.10*(x+730)))
    def warp(pt):
        x,y,z=pt.T
        v=side*y-z
        h=side*y+z
        envelope=2*np.interp(x,xs,outer_y)-v
        delta=wall_offset(x,v)*smooth((h-envelope+61)/38.)
        return np.column_stack((x,y+side*delta/2,z+delta/2))
    def warp_face(poly):
        out=np.array(poly)
        pts=out[:,:3].copy()
        out[:,:3]=warp(pts)
        jac=np.stack([(warp(pts+d)-warp(pts-d))/.06 for d in np.eye(3)*.03],axis=2)
        assert np.min(np.linalg.det(jac))>.15
        out[:,3:6]=unit(np.linalg.solve(jac.transpose(0,2,1),out[:,3:6,None])[:,:,0])
        return out
    for k in keys:
        mesh,spec,uv=sources[k];arr=np.asarray(mesh.faces);out=io.Surface()
        materials=np.array(list(spec['slotAssets']))[mesh.slots]
        mask=(np.logical_and.reduce([s.max(axis=1)>-.001 for s in extra_planes(arr)])
              & ~np.isin(materials,('mat_0237','mat_0239')))
        for tri,slot,cut in zip(mesh.faces,mesh.slots,mask):
            if not cut:out.add(tri,slot);continue
            poly=tri
            for index in range(5):
                poly,rest=divide(poly,extra_planes(poly)[index])
                if rest is not None:out.add(rest,slot)
                if poly is None:break
            if poly is None:continue
            pieces=[poly]
            for axis,knots in [(0,np.arange(X0+10.,X1,10.)),(1,np.arange(12.,103.,12.))]:
                divided=[]
                for piece in pieces:
                    q=piece
                    for knot in knots:
                        xx,vv,hh=coords(q)
                        d=(xx if axis==0 else vv-bounds(xx)[1])-knot
                        if d.max()<=0:break
                        q,rest=divide(q,d)
                        if rest is not None:divided.append(rest)
                        if q is None:break
                    if q is not None:divided.append(q)
                pieces=divided
            for q in pieces:out.add(warp_face(q),slot)
        sources[k]=(out,spec,uv)

    # All original edge-intersection stations must survive at the perimeter;
    # otherwise a straight replacement chord can leave an open sliver there.
    def stations(axis,vals,tol):
        out=[float(vals[0])]
        for a in sorted(set(axis)):
            if a-out[-1]>tol and a<vals[-1]-tol:out.append(float(a))
        return [*out,float(vals[-1])]
    edges=[[],[],[],[]]
    for f in outer:
        for j,d in enumerate(planes(f)[:4]):
            for i,(da,db) in enumerate(zip(d,np.roll(d,-1))):
                if da*db>=0:continue
                pt=f[i]+(f[(i+1)%3]-f[i])*(da/(da-db))
                x,v,h=coords(pt);a,b=bounds(x)
                if X0-.01<=x<=X1+.01 and a-.01<=v<=b+.01:
                    edges[j].append((float(x),float(v)))
    # Use a uniform, moderately fine interior; boundary knots are kept on the
    # boundary rows only and joined with monotone triangle strips.
    def vertex(x,v):
        h=height(x,v);a,b=bounds(x)
        xlo=max(x-.35,X0);xhi=min(x+.35,X1)
        def nearby(x):
            lo,hi=bounds(x)
            return height(x,np.clip(v,lo,hi))
        va=max(a,v-.35);vb=min(b,v+.35)
        dx=(nearby(xhi)-nearby(xlo))/(xhi-xlo)
        dv=(height(x,vb)-height(x,va))/(vb-va)
        n=unit(np.array([-dx,side*(1-dv),1+dv]))
        return np.array([x,side*(h+v)/2,(h-v)/2,*n,x*.01,v*.01,x*.0025,v*.0025])
    for upper,k,material in [(True,BODY,'K01_Ivory'),(False,jamb,FRAME)]:
        target,spec,_=sources[k];slot=list(spec['slotAssets']).index(material)
        def range_v(x):
            a,b=bounds(x);m=seam(x)
            return (a,m) if upper else (m,b)
        # Long edges of the strip follow the adjoining MAIN873 shell.
        along=np.linspace(X0,X1,71)
        boundary_x=[x for x,v in edges[2 if upper else 3]]
        all_x=stations([*along,*boundary_x],(X0,X1),.12)
        def cross(t):
            is_outer=t==(0 if upper else 1)
            codes=all_x if is_outer else along
            vs=[a+t*(b-a) for a,b in map(range_v,codes)]
            return codes,np.array([vertex(x,v) for x,v in zip(codes,vs)])
        last=None
        for t in np.linspace(0.,1.,23):
            xr,row=cross(t)
            if last is not None:
                xl,prev=last;i=j=0
                while i<len(xl)-1 or j<len(xr)-1:
                    if j==len(xr)-1 or (i<len(xl)-1 and xl[i+1]<=xr[j+1]):
                        tri=prev[i],prev[i+1],row[j];i+=1
                    else:
                        tri=prev[i],row[j+1],row[j];j+=1
                    tri=np.array(tri)
                    if np.dot(np.cross(tri[1,:3]-tri[0,:3],tri[2,:3]-tri[0,:3]),tri[:,3:6].sum(0))<0:tri=tri[::-1]
                    target.add(tri,slot)
            last=xr,row
    return {'paintSeamEndV':[left,right], 'aftSlope':aft_slope,'foreSlope':fore_slope,
            'jambTransitionCm':103.}

def make():
    keys=[BODY,'part_02479','part_02478','part_02488','part_02487']
    sources={k:load(BASE,k) for k in keys}
    overview={};entries={}
    for sign,jamb,shoulder in [(1,keys[1],keys[3]),(-1,keys[2],keys[4])]:
        overview[jamb]=make_side(sources,sign,jamb,shoulder)
    for k,(mesh,spec,uv) in sources.items():
        # The surveyed casting has vertices on the new cutting stations to
        # sub-micron accuracy. Remove only the collapsed slivers within this edit.
        f=np.asarray(mesh.faces)
        xyz=f[:,:,:3]
        short=np.linalg.norm(xyz-np.roll(xyz,1,axis=1),axis=2).min(1)<.001
        x,y,z=xyz.mean(1).T
        v=abs(y)-z
        a,b=bounds(x)
        local=(x>=X0-.02)&(x<=X1+.02)&(v>=a-.1)&(v<=b+103.1)
        sl=np.array(list(spec['slotAssets']))[mesh.slots]
        keep=~(short & local & ~np.isin(sl,('mat_0237','mat_0239')))
        mesh.faces=list(f[keep]);mesh.slots=np.asarray(mesh.slots)[keep].tolist()
        io.HERE=HERE;io.ASSET=spec['asset'].split('/Meshes/')[0];io.ORIGINS[k]=np.array(spec['pivotCm'])
        entries[k]=io.register(k,mesh,spec['slotAssets'],uv,spec['sha256'],dict(sourcePivotCm=spec['pivotCm']))
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=entries),indent=2))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'corner.json').write_text(json.dumps(overview,indent=2))
if __name__=='__main__':make()
