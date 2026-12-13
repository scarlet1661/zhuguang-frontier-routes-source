"""Verify that the swept train and its guide share a plane but no volume."""
from orbit_verify import DUMP,compile_dump,cut,extent,HERE,OUT,read,np,store,io
from isolate import digest
import sys

def run(tag):
    paths=[HERE/(k+'.inl') for k in ('orbital_pier','keel','morningstar','tramway')]
    source=paths[0].read_text('utf8').split('// This room is a protected volume')[0]+'};\n'
    from quayhead import revise
    source+='\n'.join(revise(k.stem,k.read_text('utf8')) for k in paths[1:])
    source+=DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 4;
    Metal Track;
    HighLine Bridge(Track);
    auto Origin=Bridge.at(151.,0.,-31.47);
    V3 Basis[]={Origin,Bridge.run,Bridge.lateral,Bridge.V};
    fwrite(Basis,sizeof(V3),4,outFile);
    Bridge.build();emit(Track);
    Metal Road;HighLine B(Road);B.viaduct();emit(Road);
    Metal Passenger;HighLine C(Passenger);C.coach();emit(Passenger);
    return fclose(outFile);
}"""
    raw=io.BytesIO(compile_dump(source))
    frame=np.frombuffer(raw.read(96),'<f8').reshape(4,3)
    assert abs(np.linalg.det(frame[1:]))>0.999999
    structure,guide,vehicle=[read(raw) for _ in range(3)]
    assert not raw.read()
    fixed=(np.concatenate((structure,guide))-frame[0])@frame[1:].T
    local=vehicle@frame[1:].T
    low,high=local.min((0,1)),local.max((0,1))
    # Test inside the open interval. Only the contact patch along the foot
    # of the two guides has zero clearance, to within floating point roundoff.
    high[0]+=170.
    links=cut(fixed,low+[0,0,.000001],high-[0,0,.000001])
    report=dict(inputs={str(p.name):digest(p) for p in paths},centre=frame[0].tolist(),
          low=low.tolist(),high=high.tolist(),interference=int(links.sum()),extent=extent(fixed[links]))
    print(report['low'],report['high'],report['interference'],report['extent'])
    for end in [0.,170.]:
        world=vehicle+frame[0]+end*frame[1]
        assert min(guide[:,:,0].min(),world[:,:,0].min())>400.
        assert not cut(world,[48,-34,-20],[1024,34,24]).any()
    assert not links.any()
    assert min(abs(guide.reshape(-1,3)@frame[3]-(frame[0]@frame[3]+high[2])))<.00001
    store(OUT/('guideway-'+tag+'.json'),report)
if __name__=='__main__':run(sys.argv[1])
