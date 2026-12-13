"""Check the occupied unloading bay against the actual outer pressure station.
The visible rooms and logistics contract keep their full 6 m internal width.
"""
import io,sys,hashlib
import numpy as np
from orbit_verify import compile_dump,DUMP,read,extent,cut,OUT,store
from flux import body
from darkroom import source_set

def measure(tag,proof=False):
    a=source_set(tag)
    source=body(a)
    p=a.index("struct DockJacket:OrbitPier")
    jacket=a[p:a.index("\n};",p)+3]
    code=source+"\n"+jacket+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    {Metal M;Crown A(M);A.berthHouse();emit(M);}
    {Metal M;Crown A(M);A.headstock(false);emit(M);}
    {Metal M;Crown H(M);H.customs();H.station();H.commonDecks();emit(M);}
    {Metal M;ObserverCity E(M);E.build();emit(M);}
    {Metal M;DockJacket J(M);J.hall();emit(M);}
    return fclose(outFile);
}"""
    f=io.BytesIO(compile_dump(code))
    report={}
    for part in ['house','neck','wheel','relay','sheath']:
        mesh=read(f)
        spaces={'externalStore':([-3.303,23.91,-1.69],[3.303,30.82,4.66]),'tray':([-2.58,24.3,-1.31],[2.58,30.275,2.78]),'aft':([-47.3,-13.98,-1.60],[-41.,13.98,14.0]),'bay':([-47.3,-23.94,-1.63],[47.3,23.94,17.4]),'throat':([45.9,-13.99,-1.6],[105.,13.99,14.33])}
        report[part]={}
        for name,(low,high) in spaces.items():
            failed=mesh[cut(mesh,low,high)]
            report[part][name]=len(failed)
            if len(failed):
                print(part,name,len(failed),extent(failed))
                if name=='tray':print(failed[:3].round(2))
        area=np.linalg.norm(np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0]),axis=1)
        report[part]['badNormals']=int((area<1.e-10).sum())
    assert not f.read()
    print(report if proof else 'Measured')
    if proof:
        assert all(not any(section.values()) for section in report.values())
        store(OUT/('dock-clearance-'+tag+'.json'),dict(source=hashlib.sha256(source.encode()).hexdigest(),measured=report))
if __name__=='__main__':
    measure(sys.argv[1],'--proof' in sys.argv)
