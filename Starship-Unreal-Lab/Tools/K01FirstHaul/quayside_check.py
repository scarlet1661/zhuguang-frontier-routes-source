"""One fitting jig for orbital ports. Uses the same constructors as the player build."""
from orbit_verify import DUMP,compile_dump,cut,extent,HERE,OUT,read,np,store,io,measure
import sys,hashlib

def run(place):
    asset,cls={'haven':('morningstar','Crown'),'relay':('meridian','ObserverCity')}[place]
    from quayhead import revise
    read_local=lambda name:revise(name,(HERE/(name+'.inl')).read_text('utf8'))
    s=read_local('orbital_pier').split('// This room is a protected volume')[0]+'};\n'+read_local('keel')+'\n'+read_local(asset)
    call='h.build();'
    raw=compile_dump(s+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    Metal M;
    """+cls+" h(M);"+call+"""
    emit(M);
    return fclose(outFile);
}""")
    stream=io.BytesIO(raw)
    mesh=read(stream)
    assert not stream.read() and len(mesh)>0
    area=np.linalg.norm(np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]),axis=1)*.5
    checks=measure(mesh)
    beyond={'hangar':([-52,-21,-10],[52,21,15]),'navigation':([48,-34,-20],[1024,34,24]),
            'turn':([105,-40,-26],[188,40,31])}
    if place=='relay':
        beyond['fromPort']=([311,-591,-75],[1200,40,185])
    for name,(lo,hi) in beyond.items():
        hits=cut(mesh,lo,hi)
        checks[name]=[int(hits.sum()),extent(mesh[hits])]
    print(place,len(mesh),checks['box'],area.min(),len(raw))
    for k,z in checks.items():
        if isinstance(z,list) and z[0] and k!='box':print(k,z)
    assert not (area<1.e-8).any(),extent(mesh[area<1.e-8])
    assert all(not z[0] for k,z in checks.items() if k!='box' and isinstance(z,list))
    key=hashlib.sha256(s.encode('utf8')).hexdigest()
    store(OUT/(place+'-jig-'+key[:10]+'.json'),dict(asset=asset,solid=key,tests=checks))
if __name__=='__main__':
    for item in sys.argv[1:]:run(item)
