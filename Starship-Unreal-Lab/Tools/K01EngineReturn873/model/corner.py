"""Form the forward corner of the rolled brow and louver surround in a single developed sheet."""
import numpy as np

def form(side,assets,bodykey,jambkey,skinkey,io,divide,unit):
    keys=(bodykey,jambkey,skinkey)
    xa,xb,v0,v1=-989.,-800.,306.,414.
    floor=814.
    def cv(p):return side*p[:,1]-p[:,2]
    def height(p):return side*p[:,1]+p[:,2]
    def exclusions(t):
        return (t[:,0]-xa,xb-t[:,0],cv(t)-v0,v1-cv(t),height(t)-floor)
    def filt(t):
        c=t[:,:,1]*side-t[:,:,2];h=t[:,:,1]*side+t[:,:,2]
        return ((t[:,:,0].max(1)>=xa-.1)&(t[:,:,0].min(1)<=xb+.1)&
                (c.max(1)>=v0-.1)&(c.min(1)<=v1+.1)&(h.max(1)>floor-.1))
    polys=[];tags=[]
    for k in keys:
        mesh,spec,_=assets[k];f=np.asarray(mesh.faces);idx=np.flatnonzero(filt(f))
        polys.extend(f[idx]);tags.extend(np.array(list(spec['slotAssets']))[np.array(mesh.slots)[idx]])
    from K01ShoulderJoint871.model.build import tree
    outer=tree(np.array(polys))
    def hit(x,v):
        p,n,i,d=outer.ray_cast((x,side*(690+.5*v),690-.5*v),(0,-side,-1))
        assert i is not None,(side,x,v)
        return abs(p.y)+p.z,tags[i]
    def value(x,v):return hit(float(x),float(v))[0]
    def fade(t):return t*t*(3.-2.*t)
    def paint_edge(x):
        samples=np.linspace(v0,v1,360)
        sense=[hit(x,v)[1] in ('K01_SageFrame','K01_CastSlate','K01_Plenum') for v in samples]
        i=next((k for k in range(len(sense)-8) if all(sense[k:k+8])),len(samples)-1)
        return samples[i]
    ends=[paint_edge(x) for x in (xa,xb)]
    assert all(v0+3<v<v1-3 for v in ends),ends
    def colour(x):
        w=fade((x-xa)/(xb-xa))
        return ends[0]+(ends[1]-ends[0])*w
    def fair(fn,a,b,width):
        q=np.linspace(a,b,int(np.ceil((b-a)*2))+1)
        raw=np.array([fn(x) for x in q])
        radius=int(width*5)
        g=np.exp(-.5*(np.arange(-radius,radius+1)/(width*2))**2);g/=g.sum()
        sm=np.convolve(np.pad(raw,(radius,radius),mode='edge'),g,mode='valid')
        sm+=(raw[0]-sm[0])*np.exp(-((q-a)/width)**2)+(raw[-1]-sm[-1])*np.exp(-((b-q)/width)**2)
        return lambda x:np.interp(x,q,sm)
    left=fair(lambda v:value(xa,v),v0,v1,11.)
    right=fair(lambda v:value(xb,v),v0,v1,12.)
    crown=fair(lambda x:value(x,v0),xa,xb,14.)
    wall=fair(lambda x:value(x,v1),xa,xb,14.)
    left0,left1=value(xa,v0),value(xa,v1)
    right0,right1=value(xb,v0),value(xb,v1)
    def surface(x,v):
        u=(x-xa)/(xb-xa);t=(v-v0)/(v1-v0)
        # Keep old tooling marks at the boundary, without carrying each short
        # change of slope all the way across the new visible corner.
        h=(1-u)*left(v)+u*right(v)
        h+=(1-t)*(crown(x)-((1-u)*left0+u*right0))+t*(wall(x)-((1-u)*left1+u*right1))
        for dist,raw,sm,width in [(x-xa,value(xa,v),left(v),15),(xb-x,value(xb,v),right(v),15),
                                  (v-v0,value(x,v0),crown(x),14),(v1-v,value(x,v1),wall(x),14)]:
            h+=(raw-sm)*(1-fade(min(1.,dist/width)))
        return h
    for k in keys:
        mesh,spec,_=assets[k];f=np.array(mesh.faces);mask=filt(f);out=io.Surface()
        for i,(p,slot) in enumerate(zip(mesh.faces,mesh.slots)):
            if not mask[i]:
                out.add(p,slot);continue
            t=p
            for j in range(5):
                d=exclusions(t)[j]
                t,rest=divide(t,d)
                if rest is not None:out.add(rest,slot)
                if t is None:break
        assets[k]=(out,*assets[k][1:])
    xs=np.linspace(xa,xb,35);rows=np.linspace(0,1,17)
    for upper,k,material in [(True,bodykey,'K01_Ivory'),(False,jambkey,'K01_SageFrame')]:
        mesh,spec,_=assets[k];slot=list(spec['slotAssets']).index(material)
        grid=[]
        for x in xs:
            vs=v0+(colour(x)-v0)*rows if upper else colour(x)+(v1-colour(x))*rows
            ps=[]
            for v in vs:
                h=surface(x,v);y=(h+v)/2;z=(h-v)/2
                # Evaluate both derivatives in the same projected basis on the paint seam.
                x0=max(xa,x-.24);x1=min(xb,x+.24);a=max(v0,v-.24);b=min(v1,v+.24)
                dx=(surface(x1,v)-surface(x0,v))/(x1-x0);dv=(surface(x,b)-surface(x,a))/(b-a)
                no=unit(np.array([-dx,side*(1-dv),1+dv]))
                ps.append([x,side*y,z,*no,x*.01,v*.01,x*.0025,v*.0025])
            grid.append(ps)
        g=np.array(grid)
        for i in range(len(g)-1):
            for j in range(len(rows)-1):mesh.add(g[[i,i+1,i+1,i],[j,j,j+1,j+1]],slot)
    return dict(roofToRailCm=[xa,xb],colourEndsV=np.round(ends,3).tolist())
