"""Run the actual emitters before admitting a new pressure-volume extension."""
from orbit_verify import DUMP,compile_dump,cut,extent,HERE,OUT,read,np,store,digest,io
def run(filename='canopy.inl',klass='WFCultivationArc',test='meadow'):
    s=(HERE/'orbital_pier.inl').read_text('utf8')
    s=s[:s.index('// This room is a protected volume')]+'};\n'
    source=HERE/filename
    add=source.read_text('utf8')
    raw=compile_dump(s+add+DUMP+'''
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    Metal M;
    '''+klass+''' h(M);
    h.build();
    emit(M);
    return fclose(outFile);
}''')
    stream=io.BytesIO(raw)
    a=read(stream)
    assert not stream.read() and np.isfinite(a).all()
    areas=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5
    print(len(a),extent(a),float(areas.min()),int((areas<1.e-8).sum()))
    assert not (areas<1.e-8).any()
    bounds={'bay':([-59,-19,-9],[56,19,14]),
            'opening':([53,-34,-19],[285,34,19]),
            'aligned':([265,-56,-46],[455,56,40])}
    out=dict(unit=filename,triangles=len(a),hash=digest(source),minArea=float(areas.min()),bounds=extent(a),sweeps={})
    for name,(lo,hi) in bounds.items():
        bad=cut(a,lo,hi)
        print(name,int(bad.sum()))
        out['sweeps'][name]=dict(metres=[lo,hi],hits=int(bad.sum()))
        assert not bad.any()
    store(OUT/('access-'+test+'-'+digest(source)[:12]+'.json'),out)
if __name__=='__main__':run()
