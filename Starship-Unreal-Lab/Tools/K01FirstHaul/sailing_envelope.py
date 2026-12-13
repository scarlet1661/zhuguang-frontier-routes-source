"""Project the aperture and the actual exit direction into the station frame.
Check the inter-terminal rays even after quantum clearance releases collision.
Units metres. For the station emitters and traffic only, not celestial bodies.
"""
import io,sys,hashlib
import numpy as np
from orbit_verify import HERE,DUMP,read,cut,extent,store,compile_dump,OUT
from darkroom import source_set
from flux import body
from sun_print import unit,geometry

def geometry_source(tag):
    s=source_set(tag)
    terms=body(s)+(HERE/'tramway.inl').read_text("utf-8")
    glass=s[s.index("struct WFCultivationArc : OrbitPier"):s.index('struct Keel : OrbitPier')]
    freighter=geometry(['freight'],True)[1].replace('stock(M);','emit(M);')
    if "struct WFCultivationArc : OrbitPier" in terms:glass=''
    return terms+glass+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    {Metal M;Crown it(M);it.build();HighLine a(M);a.viaduct();emit(M);}
    {Metal M;ObserverCity it(M);it.build();emit(M);}
    {Metal M;WFCultivationArc it(M);it.build();emit(M);}
"""+freighter+"""
    {Metal M;ObserverCity it(M);it.customsCab();emit(M);}
    return fclose(outFile);
}
"""
def forms(source):
    d=io.BytesIO(compile_dump(source))
    meshes={n:read(d) for n in ('haven','relay','meadow','attendant','car')}
    assert not d.read(1)
    meshes['relay']=np.concatenate((meshes['relay'],meshes.pop('attendant')))
    return meshes
def frame(up):
    u=unit(up);axis=[0.,0.,1.]
    b=unit(axis-u*np.dot(u,axis))
    return np.array([-b,np.cross(u,b),u])
# First three destinations. Keep the visual survey at the same precision as the ephemeris.
ORIGIN={'haven':np.array([42e9,1201200000.,-9007500000.]),'relay':np.array([49e9,6e9,4e9]),
        'meadow':np.array([42007800000.,1200900000.,-8999000000.])}
FRAME=dict(haven=frame([0.,1.,0.]),relay=frame([-.2,.97,.1]),meadow=frame([.25,.96,-.1]))
def direction(a,b,p):
    return unit(FRAME[a]@(ORIGIN[b]-ORIGIN[a]+FRAME[b][0]*5.e4)-p)
def orient(p,d):
    x=unit(d)
    y=unit(np.cross([0.,0.,1.],x))
    return np.array([x,y,np.cross(x,y)])
def straight(t,p,d,radius=0.,length=1800.):
    rot=orient(p,d)
    inside=cut((t-p)@rot.T,[0.,-radius,-radius],[length,radius,radius])
    return int(inside.sum()),extent(t[inside])
def initial(tag):
    code=geometry_source(tag)
    meshes=forms(code)
    for n,m in meshes.items():print(n,len(m),extent(m))
    for a in ORIGIN:
        for b in ORIGIN:
            if b==a:continue
            x=np.array([160.,0.,0.])
            vector=direction(a,b,x)
            print(a,b,vector.round(4),straight(meshes[a],x,vector,10.))
def scan(tag,write):
    from itertools import product
    code=geometry_source(tag)
    meshes=forms(code)
    ans=dict(version=tag,source=hashlib.sha256(code.encode()).hexdigest(),
        geometry={k:dict(triangles=len(v),bounds=extent(v))for k,v in meshes.items()})
    report=ans['newApertures']={}
    # Union of all admissible offsets. Each control polygon increases in
    # x. y,z are convex combinations of start and gate, individually monotone.
    # Thus each subrange is bounded by its largest and smallest end coordinates.
    t=meshes['haven'];t=t[(t.max(1)[:,0]>70.) & (t.min(1)[:,0]<330.)]
    entries=np.array(list(product([100.,105.],[-5.,5.],[-2.,2.])))
    for name,seconds,gate in [('relay',7.,[290.,-26.,6.]),('meadow',8.,[234.,0.,198.])]:
        d=direction('haven',name,gate)
        entry=entries[:,None,:];axis=np.array([1.,0.,0.])
        dv=axis*(120./4.5)*seconds/5
        points=np.concatenate([entry,entry+dv,entry+dv*2.,np.tile(gate,(8,3,1))],axis=1)
        a=np.linspace(0.,1.,65)[None,:,None,None];curve=points[:,None,:,:]
        for _ in range(5):curve=curve[:,:,1:]*a+curve[:,:,:-1]*(1.-a)
        high=np.maximum(curve[:,1:,0],curve[:,:-1,0]).max(0)
        low=np.minimum(curve[:,1:,0],curve[:,:-1,0]).min(0)
        radius=22.
        keep=t[(t.max(1)>low.min(0)-radius).all(1)&(t.min(1)<high.max(0)+radius).all(1)]
        hits=np.zeros(len(keep),bool)
        for p,q in zip(low,high):hits|=cut(keep,p-radius,q+radius)
        after=straight(meshes['haven'],gate,d,radius)
        past=straight(meshes['haven'],[160.,0.,0.],direction('haven',name,[160.,0.,0.]),10.)
        report[name]=dict(gate=gate,newOutgoing=d.tolist(),seconds=seconds,
            radiusMetres=radius,departureHits=int(hits.sum()),hitBounds=extent(keep[hits]),
            outgoingHits=after[0],outgoingExtents=after[1],oldRay10m=past)
        print(name,report[name])
    cab=meshes['car']
    # The car travels continuously through [-45.4,45.4] on a 6.6% grade.
    # Clip its whole swept box one metre at a time against the final axis.
    centred=[]
    for e in np.linspace(-45.4,45.4,93)[:-1]:
        v=cab+np.array([222.,e,29.38+e*.066])
        if cut(v,[38.,-21.,-20.066],[305.,20.,20.]).any():centred.append(float(e))
    ans.update(carAt20Metres=centred)
    print('car at inner gate',extent(cab),centred[:3])
    assert not centred and all(r['departureHits']==r['outgoingHits']==0 for r in report.values())
    if write:store(OUT/('departure-'+tag+'.json'),ans)
if __name__=='__main__':
    if '--initial' in sys.argv:initial(sys.argv[1])
    else:scan(sys.argv[1],'--proof' in sys.argv)
