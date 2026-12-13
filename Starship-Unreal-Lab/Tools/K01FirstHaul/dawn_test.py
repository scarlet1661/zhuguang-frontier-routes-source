"""Compile the actual port generator, clip its native faces against both approaches."""
from canopy_test import DUMP,compile_dump,cut,extent,HERE,OUT,read,np,store,digest,io
def run(extra=''):
    full=(HERE/'orbital_pier.inl').read_text('utf8')
    src=HERE/'dawn_habitat.inl'
    source=src.read_text('utf8')
    s=full[:full.index('// This room is a protected volume')]+'};\n'+source
    functions='DawnPort h(M); h.build();'
    if extra:
        f=HERE/extra
        s+=f.read_text('utf8')
        functions='DawnMoorings berth(M);berth.build();'
    raw=compile_dump(s+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    Metal M;"""+functions+"""
    emit(M);
    return fclose(outFile);
}""")
    stream=io.BytesIO(raw);a=read(stream)
    assert not stream.read() and np.isfinite(a).all()
    areas=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5
    print(len(a),extent(a),float(areas.min()),int((areas<1e-8).sum()))
    assert not (areas<1.e-8).any()
    bounds={'hangar':([-52,-21,-10],[52,21,15]),'navigation':([48,-34,-20],[1024,34,24]),
            'turn':([105,-40,-26],[188,40,31])}
    summary=dict(habitat=digest(src),dock=digest(f) if extra else None,faces=len(a),bounds=extent(a),tests={})
    for name,(lo,hi) in bounds.items():
        bad=cut(a,lo,hi);print(name,int(bad.sum()))
        summary["tests"][name]=int(bad.sum())
        if bad.any():print(a[bad].min(axis=(0,1)),a[bad].max(axis=(0,1)))
        assert not bad.any()
    store(OUT/('dawn-'+(summary['dock'] or summary['habitat'])[:12]+'.json'),summary)
    return a
if __name__=='__main__':
    import sys
    run(*sys.argv[1:])
