"""Integrate the two outboard structures with recorded arrival splines and the
unobstructed outgoing rays. No manipulation of aircraft or release clients."""
import hashlib,sys,json
from sailing_envelope import ORIGIN, direction, forms, straight, extent, cut, OUT, np, store, geometry_source

def audit(tag, watch, farm):
    program=geometry_source(tag)
    meshes=forms(program)
    result=dict(version=tag,solid=hashlib.sha256(program.encode()).hexdigest(),ports={})
    for port,trial in [('relay',watch),('meadow',farm)]:
        tris=meshes[port]
        assert np.isfinite(tris).all()
        f=OUT/'tests'/trial/'samples.json'
        record=json.loads(f.read_text('utf-8-sig'))
        raw=np.asarray([r['scene']['inBay']for r in record if r.get('scene',{}).get('basis')==port])*.01
        # Check an expanded hull over the union of successive sample pairs,
        # from first range below 1300 m until the return through the door.
        enter=raw[(raw[:,0]<1300.)&(raw[:,0]>65.)]
        assert len(enter)>20 and enter[:,0].min()<88. and enter[:,0].max()>720.
        dmin=tris.min(1)
        dmax=tris.max(1)
        hits=np.zeros(len(tris),bool)
        for a,b in zip(enter,enter[1:]):
            lo=np.minimum(a,b)-22.;hi=np.maximum(a,b)+22.
            choose=(dmin[:,0]<hi[0]) & (dmax[:,0]>lo[0]) & (dmin[:,1]<hi[1]) & (dmax[:,1]>lo[1])
            hits[choose]|=cut(tris[choose],lo,hi)
        # The full turning cube has a lower half extending 22 m below
        # deck. Only when backing beyond 70 m does it meet the pre-existing
        # apron (x<=47.8, z<=-10.468). Report that intersection explicitly.
        # Independently forbid any obstacle above that apron, and through
        # the entire turn. Check both paths including the forward rim, which
        # lies beyond the actual settled approach slot.
        apron=tris[hits]
        present=bool(len(apron))
        if present:
            assert port=='relay' and bool(cut(apron,[-1.,-22.,-10.],[1350.,22.,22.]).sum()==0)
            assert float(apron.max((0,1))[0])<48. and float(apron.max((0,1))[2])<-10.
        corridor=cut(tris,[48.,-22.,-22.],[260.,22.,22.])
        exits={}
        for other in ORIGIN:
            if other==port:continue
            origin=[160.,0.,0.]
            ray=direction(port,other,origin)
            num,bounds=straight(tris,origin,ray,22.)
            exits[other]=dict(hits=num,bounds=bounds)
        result['ports'][port]=dict(profile=trial,triangles=len(tris),samples=len(enter),radiusMetres=22.,
              hits=int(corridor.sum()),bounds=extent(tris[corridor]),turnAndApronHull=int(hits.sum()),apronBounds=extent(apron),outbound=exits)
        print(port,result['ports'][port])
    result['passed']=all(t['hits']==0 and all(r['hits']==0 for r in t['outbound'].values())for t in result['ports'].values())
    store(OUT/('outboard-'+tag+'.json'),result)
    assert result['passed']
if __name__=='__main__':audit(*sys.argv[1:])
