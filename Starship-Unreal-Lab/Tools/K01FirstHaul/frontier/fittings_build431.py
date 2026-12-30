"""Red Kestrel T0014, editable centimetre masters. Python 3.13, manifold3d 3.5.5.
The re-export consumes the accepted S100 author cells and the installed H86 manifest;
no imported shop props or companion runtime files. Source transforms are ship space.
"""
from pathlib import Path
import json, sys, math
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent))
from bench_fit304 import decode,solids,m
from frontier.galley338 import unit
M=m.Manifold
CS=m.CrossSection
pi=math.pi
# Runtime material names used in the existing bench, then the slot numbers in Dining.
DARK='mat_0233'
SOFT='mat_0027'
BLUE='graphite'
BRIGHT='mat_0081'
BODY='mat_0004'
BACK='mat_0028'
DULL='mat_0003'
GOLD='amber'
BRUSH='mat_0238'
WORK='Lead'
RACK='Spare'
MESS='Drink'
ROOT=HERE.parents[2]
BIN=ROOT.parent/'Starship-Interior/artifacts/gameplay-art/HarborDesk/Desk100/asset'

def cyl(rad,lo,hi,n=40,r2=None):
    return M.cylinder(hi-lo,rad,rad if r2 is None else r2,n).translate((0,0,lo))

def ring(r,h,lo,hi,n=40):
    return cyl(r,lo,hi,n)-cyl(h,lo-.2,hi+.2,n)

def axial(lo,hi,y,z,r,n=32):
    return cyl(r,lo,hi,n).rotate((0,90,0)).translate((0,y,z))

def turned(profile,n=48):
    return CS([np.asarray(profile,dtype=float)],m.FillRule.EvenOdd).revolve(n)

def billet(dx,dy,dz,r,at):
    # Radius is the corner formed by the brake, smaller than either half width.
    face=CS.square((dx-2*r,dy-2*r),True).offset(r,m.JoinType.Round,2.,24)
    return face.extrude(dz).translate(at)

def plate(lo,hi,y,z,w,h,r):
    return billet(h,w,hi-lo,r,(0,0,lo)).rotate((0,90,0)).translate((0,y,z))

def torus(r,t,z,segments=48):
    return CS.circle(t,10).translate((r,z)).revolve(segments)

def helix(radius,thick,turns,pitch,axis,z):
    # Side exits run tangentially to each flexible strain relief.
    n=int(turns*64)
    t=np.arange(n+1)*(2.*pi/64.)
    q=t+pi/2
    p=np.column_stack((axis+pitch*t/(2*pi),radius*np.sin(q),z-radius*np.cos(q)))
    r=np.column_stack((q*0,np.sin(q),-np.cos(q)))
    b=unit(np.cross(r,np.column_stack((np.full_like(q,pitch/(2*pi)),radius*np.cos(q),radius*np.sin(q)))))
    sides=12
    angle=np.arange(sides)*2*pi/sides
    v=p[:,None,:]+thick*(np.cos(angle)[None,:,None]*r[:,None,:]+np.sin(angle)[None,:,None]*b[:,None,:])
    i=np.arange(n*sides)
    j=i+1-(i%sides==sides-1)*sides
    a=np.arange(1,sides-1);last=n*sides
    tri=np.vstack([np.column_stack([i,j,j+sides]),np.column_stack([i,j+sides,i+sides]),
                   np.column_stack([a*0,a+1,a]),np.column_stack([a*0+last,a+last,a+last+1])])
    def cast(f):
        return M(m.Mesh64(np.ascontiguousarray(v.reshape(-1,3)),np.ascontiguousarray(f,dtype=np.uint64)))
    w=cast(tri)
    return w if w.volume()>0 else cast(tri[:,::-1])

def lead(add):
    # Two four-mm clamps on the upper tool rail. A roll lip stops the cable
    # walking off the saddle. Park both capped leads on the bottom of the spool.
    def put(name,mat,shape):
        add(WORK,name,mat,shape.translate((-964.4,-29.5,0)))
    bracket=plate(0,.6,0,155.8,14.6,3.15,.56)
    for j in (-1,1):
        put('washer'+str(j),DARK,axial(.6,.86,6.1*j,155.8,.78))
        put('bolt'+str(j),BRIGHT,axial(.86,1.12,6.1*j,155.8,.52,6)-axial(.94,1.3,6.1*j,155.8,.24,6))
    put('anchor',BRUSH,bracket)
    # The cable hangs over a curved saddle with a returned front lip.
    z=147.3
    yoke=plate(.6,1.3,0,152.,8.8,10.4,.83)
    core=(axial(1.3,6.8,0,z,6.29,64)-axial(1.,7.,0,z,5.81,64))^plate(1.,7.,0,z+5.,9.4,6.,.35)
    put('saddle',BLUE,yoke+core)
    lip=plate(6.8,7.38,0,z+6.6,10.1,3.5,.95)-plate(6.7,7.5,0,z+6.98,5.6,.9,.43)
    put('catch',BRUSH,lip)
    coil=helix(6.74,.45,3.5,1.08,2.54,z)
    for j,(x,side)in enumerate(((2.54,1),(6.32,-1))):
        y=6.74*side
        end=z-8.22
        def bar(r,a,b,n=28):return cyl(r,a,b,n).translate((x,y,0))
        lead=bar(.45,end,z+.12,12)
        ball=M.sphere(.45,24).translate((x,y,z))
        coil=coil+lead+ball
        sleeve=cyl(.85,end-1.77,end,20,.45).translate((x,y,0))
        put('boot'+str(j),DARK,sleeve)
        put('ferrule'+str(j),BRIGHT,bar(.87,end-2.55,end-1.77))
        grip=bar(.95,end-9.3,end-2.55)
        for i in range(5):
            grip+=bar(1.026,end-4.15-i*.77,end-3.97-i*.77)
        put('grip'+str(j),BLUE if j==0 else DULL,grip)
        put('index'+str(j),GOLD,bar(1.04,end-10.17,end-9.3))
        put('collar'+str(j),DARK,bar(1.18,end-10.88,end-10.17,12))
        put('insulator'+str(j),BODY,bar(.79,end-12.52,end-10.88))
        put('bayonet'+str(j),BRIGHT,bar(.63,end-13.45,end-12.52)-bar(.35,end-13.5,end-12.87))
    put('lead',GOLD,coil)

def spare(add,stock):
    # A service filter occupies the vacant fourth place on the consumables rack.
    # Reuse the shipped S100 foot, saddle and spring, including their clearances.
    original=json.loads((BIN/'source.json').read_bytes())['catalog']
    names={k.split(' | ')[-1]:v[1]for k,v in original.items()}
    for k in ['foot','saddle','clamp','clamp post 01','clamp post 02','clamp latch']:
        item='canister 3 '+k
        add(RACK,k,names[item],stock[item].translate((0,19.4,0)))
    def put(k,mat,shape):add(RACK,k,mat,shape.translate((-955.,169.4,162.)))
    # Replaceable pleated screen, closed travel covers on both ends.
    def foot(lo,hi,r):return cyl(r,lo,hi,48)
    put('shoe',BLUE,turned([(0,0),(6.6,0),(6.92,.36),(6.92,2.1),(6.55,2.4),(0,2.4)]))
    put('seal',SOFT,foot(2.4,2.91,6.42))
    put('heel',BRIGHT,foot(2.91,3.75,6.84))
    q=np.arange(80)*2*pi/80
    shape=CS([np.c_[np.cos(q),np.sin(q)]*np.tile([6.34,5.28],40)[:,None]])
    put('pleats',BODY,shape.extrude(12.45).translate((0,0,3.75)))
    for j in range(6):
        angle=j*60.+2.
        put('rib'+str(j),BLUE,ring(6.79,6.39,3.75,16.2,48)^
            billet(.75,1.3,13.,.1,(6.49,0,3.53)).rotate((0,0,angle)))
    put('throat',DULL,foot(16.2,17.,6.92))
    put('seat',BLUE,foot(17.,21.1,6.89))
    put('witness',GOLD,foot(21.1,22.24,6.82))
    put('rim',BRIGHT,turned([(0,22.24),(6.82,22.24),(6.82,23.4),(6.5,23.8),(4.18,23.8),(4.18,25.43),(0,25.43)]))
    put('gasket',SOFT,foot(25.43,25.86,4.08))
    put('cap',DARK,foot(25.86,27.8,4.27))
    put('bridge',BRUSH,billet(6.7,1.8,1.48,.53,(0.,0.,27.8)).rotate((0,0,21)))

def flask(add):
    # The mug already contains the drink. Leave the tray and terminal free,
    # docking the insulated flask beside the aft edge of the table.
    def put(k,slot,shape):
        add(MESS,k,slot,shape.rotate((0,0,-31.)).translate((179.8,266.,86.75)))
    def shaft(lo,hi,r,n=48):return cyl(r,lo,hi,n)
    put('foot',4,shaft(0,.29,6.04))
    foot=turned([(0,.29),(6.06,.29),(6.06,.62),(5.72,.93),(5.27,.93),
                 (5.27,2.34),(4.98,2.7),(4.69,2.7),(4.69,.8),(0,.8)])
    put('socket',0,foot)
    put('buffer',4,turned([(4.69,.8),(4.69,2.7),(4.6,2.84),(4.48,2.84),(4.48,.8)]))
    put('retainer',3,ring(5.39,5.27,1.27,2.07,48))
    put('base',6,turned([(0,.8),(4.38,.8),(4.48,.9),(4.48,3.5),(4.34,3.69),(0,3.69)]))
    put('wiper',4,shaft(3.69,4.1,4.37))
    put('pot',7,turned([(0,4.10),(4.36,4.10),(4.48,4.36),(4.48,18.5),(4.4,18.77),
                      (4.3,18.95),(4.13,19.14),(3.53,19.73),(3.37,20.07),(3.37,20.52),(0,20.52)],64))
    for i,z in enumerate((5.23,5.83)):
        put('rolled base '+str(i),3,ring(4.546,4.48,z,z+.24,64))
    put('strap',0,ring(4.59,4.48,14.45,16.65,64))
    put('neck',6,shaft(20.52,21.52,3.51))
    put('seal',4,shaft(21.52,21.91,3.28))
    put('lip',3,shaft(21.91,22.51,3.89))
    lid=turned([(0,22.51),(3.92,22.51),(3.92,25.86),(3.86,26.14),(3.71,26.34),(3.52,26.4),
                (2.89,26.4),(2.66,26.14),(2.66,26.04),(0,26.04)])
    flute=cyl(.23,22.93,25.64,12).translate((4.08,0,0))
    lid-=M.batch_boolean([flute.rotate((0,0,i*10.))for i in range(36)],m.OpType.Add)
    put('lid',0,lid)
    put('button',2,shaft(26.04,26.16,2.13))
    # Folded carry loop, sprung ears at the pivot. Soft grip is separate from the wire.
    arc=CS.square((2.08,8.28),True).offset(1.08,m.JoinType.Round,2.,28)
    arc-=CS.square((2.08,8.28),True).offset(.51,m.JoinType.Round,2.,28)
    hoop=arc.extrude(1.38).rotate((90,0,0)).translate((-7.0,.69,11.24))
    yoke=plate(-6.8,-4.16,0,15.55,3.1,2.,.6)-shaft(14.,17.,4.59,64)
    for i in (-1,1):
        pivot=cyl(.62,.69,1.94,24).rotate((-90*i,0,0)).translate((-5.55,0,15.55))
        yoke+=pivot
    put('yoke',2,yoke)
    grip=billet(1.3,1.86,7.7,.57,(-8.86,0,7.39))
    put('wrap',4,grip)
    put('handle',6,hoop-grip-yoke)

def generate():
    result={}
    def add(g,name,mat,obj):
        assert obj.status()==m.Error.NoError and obj.volume()>0,(name,obj.status(),obj.volume())
        assert (g,name)not in result
        result[g,name]=mat,obj
    stock=solids(decode(BIN)[0])
    lead(add)
    spare(add,stock)
    flask(add)
    return result,stock

def tris(solid):
    raw=solid.to_mesh64()
    return raw.vert_properties[:,:3][raw.tri_verts].astype('f').astype('d')

def clear(objects,stock):
    moving={name:obj for name,(_,obj) in objects.items()}
    supports={(None,k):v for k,v in stock.items()}
    # Table top support is measured on the installed retained table, not the rough base.
    supports[None,'table']=m.Manifold.cube((42,36,2)).translate((165,247,84.75))
    all_shapes={**supports,**moving}
    bb={name:np.asarray(obj.bounding_box())for name,obj in all_shapes.items()}
    errors=[]
    touch={k:set()for k in all_shapes}
    worst=0.
    tested=0
    for k,s in moving.items():
        a=bb[k]
        for t,w in all_shapes.items():
            if t==k:continue
            if t in moving and t<k:continue
            b=bb[t]
            gap=np.maximum(a[:3],b[:3])-np.minimum(a[3:],b[3:])
            if gap.max()>.0101:continue
            tested+=1
            if gap.max()<0:
                vol=abs((s^w).volume())
                if vol>.0005:errors.append((k,t,round(vol,6)))
                worst=max(vol,worst)
            if s.min_gap(w,.1)<=.01:
                touch[k].add(t);touch[t].add(k)
    reached=set(supports)
    while True:
        more=reached|{k for k,v in touch.items()if v&reached}
        if reached==more:break
        reached=more
    anchors=[(k,t)for k in moving for t in touch[k]if t in supports]
    return dict(overlap=errors,loose=sorted(set(moving)-reached),pairs=tested,
                stock=len(stock),contacts=sorted(anchors),maximumOverlapCm3=round(worst,9))

def surface(members):
    # Keep sharp edges at true folds. Area-normalized smooth normals avoid seams
    # on the slender return of a handle beside a large panel.
    v=[]
    for obj in members:
        raw=obj.to_mesh64()
        point=raw.vert_properties[:,:3].astype('f').astype('d')
        faces=raw.tri_verts.astype('i')
        a,b,c=point[faces.T]
        norm=np.cross(b-a,c-a)
        keep=np.linalg.norm(norm,axis=1)>1.e-8
        faces=faces[keep];norm=unit(norm[keep])
        idx=faces.ravel()
        q=np.repeat(norm,3,0)
        d=np.bincount(idx)
        n=np.zeros(q.shape)
        links=np.full((len(d),d.max()),len(q))
        order=np.argsort(idx)
        links[idx[order],np.arange(len(idx))-np.repeat(d.cumsum()-d,d)]=order
        alln=np.vstack([q,[0,0,0]])
        for col in links.T:
            side=alln[col[idx]]
            n+=np.where(np.sum(side*q,axis=1)[:,None]>.78,side,0.)
        n=unit(n)
        # Stable local triplanar coordinates. Projection seams belong to
        # the tangent split, not the normal split.
        p=point[idx]
        axis=np.argmax(np.abs(q),axis=1)
        tangent=np.eye(3)[(axis+1)%3]
        along=unit(tangent-n*(tangent*n).sum(axis=1,keepdims=True))
        origin=p-p.mean(axis=0)
        tex=np.c_[(origin*tangent).sum(axis=1),(origin*np.eye(3)[(axis+2)%3]).sum(axis=1)]/32.
        uv=tex-np.floor(np.mean(tex,axis=0))
        sign=np.where((np.cross(n,along)*np.eye(3)[(axis+2)%3]).sum(1)<0,-1.,1.)
        a=np.column_stack((p,(n*32766).round(),(along*32766).round(),sign,(uv*1024).round(),(uv*512).round()))
        assert np.isfinite(a).all() and np.max(np.abs(a[:,3:]))<32767
        v.append(a)
    real,inv=np.unique(np.vstack(v),axis=0,return_inverse=True)
    assert 0<len(real)<65536
    return real,inv.reshape(-1,3)[:,::-1].copy()

def encoded(objects):
    import zlib,base64
    buf=[]
    for zone in (WORK,RACK,MESS):
        stream=bytearray()
        table=[]
        mats=sorted({mat for (k,_),(mat,x)in objects.items() if k==zone})
        for mat in mats:
            v,f=surface([x for (k,_),(m,x)in objects.items()if k==zone and mat==m])
            nm=mat if isinstance(mat,str)else 'Dining'
            table.append('{%d,%d,%d,TEXT("%s")}'%(len(v),f.size,mat if isinstance(mat,int)else -1,nm))
            stream+=v[:,:3].astype('<f').tobytes()
            stream+=v[:,3:].astype('<i2').tobytes()
            stream+=f.astype('<u2').tobytes()
        enc=base64.b64encode(zlib.compress(stream,9)).decode()
        assert zlib.decompress(base64.b64decode(enc))==stream
        buf.append('static const TCHAR*const '+zone+'Text[]={\n'+',\n'.join('TEXT("'+enc[k:k+4096]+'")'for k in range(0,len(enc),4096))+'\n};')
        buf.append('static constexpr int32 '+zone+'Bytes='+str(len(stream))+';')
        buf.append('static const FPanel '+zone+'Layout[]={\n'+',\n'.join(table)+'};')
    return '\n'.join(buf)+'\n'

def export(dst):
    objects,stock=generate()
    report=clear(objects,stock)
    assert not report['loose'] and not report['overlap'],report
    payload=encoded(objects)
    with dst.open('x',encoding='ascii',newline='\n')as f:f.write(payload)

if __name__=='__main__':
    path=Path(sys.argv[1])
    if not path.is_absolute() or path.resolve()!=path:raise ValueError('absolute output required')
    export(path)
