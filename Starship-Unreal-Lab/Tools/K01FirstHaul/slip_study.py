"""Daybreak. Headless inspection of actual station cuts and reverse faces.
Materials here are a simple diffuse review palette. No game pixels or labels.
"""
import sys, io
from PIL import Image,ImageDraw,ImageFont
from sun_print import artwork,eye
from orbit_verify import OUT,HERE,DUMP,compile_dump,cut,extent,read,np,store,digest
def src():
    toolkit=(HERE/'orbital_pier.inl').read_text('utf-8')
    toolkit=toolkit[:toolkit.index('// This room is a protected volume')]+'};\n'
    return toolkit+(HERE/'observatory.inl').read_text('utf-8')
def check():
    summary={}
    body=src()+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 1;
    {Metal M;Daybreak D(M);D.instrument();emit(M);}
    for(int n=-1;n<=1;n++){Metal M;Daybreak D(M);D.port(n);emit(M);}
    for(int i=-1;i<=1;i++){
        auto pt=Daybreak::socket(i);
        if(fwrite(&pt,sizeof(pt),1,outFile)!=1)return 2;
    }
    return fclose(outFile);
}"""
    stream=io.BytesIO(compile_dump(body))
    optic=read(stream)
    meshes=[read(stream) for _ in range(3)]
    origins=np.frombuffer(stream.read(72),dtype='<f8').reshape(3,3)
    assert np.all(origins[:,(0,2)]==0) and np.all(np.diff(origins[:,1])>60),origins
    for i in [-1,0,1]:
        mesh=meshes[i+1]
        a=np.concatenate((optic,mesh),axis=0)
        areas=np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)*.5
        assert np.isfinite(a).all()
        if i==0 and np.any(areas<1.e-9):print('Degenerate',int((areas<1.e-9).sum()),'example',a[areas<1.e-9][:2].round(3))
        rec=summary[i]=dict(bounds=extent(a),optic=len(optic),slip=len(mesh),smallest=float(areas.min()),bad={})
        for lane in [-1,0,1]:
            off=origins[lane+1]
            for what,lo,hi in (('passage',[-39,-12.9,-1.52],[58,12.9,13.7]),('turn',[58,-27,-20],[155,27,24]),('approach',[156,-23,-21],[1500,23,25])):
                bad=cut(a,np.array(lo)+off,np.array(hi)+off)
                if bad.any():rec['bad'][f'{lane}/{what}']=(int(bad.sum()),extent(a[bad]))
    assert not stream.read()
    print(summary)
    assert all(not s['bad'] and s['smallest']>1.e-9 for s in summary.values())
    store(OUT/'daybreak'/('check-'+digest(HERE/'observatory.inl')[:10]+'.json'),summary)
def views():
    return dict(approach=eye(1000,-336,59,0,-108,19,96),entrance=eye(435,-110,17,0,-11,0,96),
        station=eye(1146,-725,313,-213,28,183,59),behind=eye(-1380,-745,-451,-290,0,181,58),
        below=eye(521,323,-694,-263,0,125,60),wide=eye(1560,-310,265,-306,0,110,43),
        dock=eye(178,0,2,0,0,0,96),reverse=eye(103,0,3,26,-202,-5,96),control=eye(100,-45,10,0,-16,10,88))
def proof(key,sz=768,aa=1,kind='paint'):
    grid=['station','behind','approach','entrance','dock','reverse']
    data=src()
    call='{Metal M;Daybreak S(M);S.instrument();S.port(0);stock(M);}'
    if kind=='clay':
        call=call.replace('stock(M);','for(int k=0;k<Count;k++)if(k!=Primer){auto& B=M.Sections[k];auto& A=M.Sections[Primer];const int n=A.Vertex.Num();for(auto &v:B.Vertex)A.Vertex.Add(v);for(auto &j:B.Face)A.Face.Add(j+n);B.Face.Reset();} stock(M);')
    if kind=='lower':grid=['wide','below','entrance','control']
    cell=artwork([views()[v] for v in grid],data,call,width=sz,aa=aa,star=(.669,.424,.621))
    h=cell[0].height
    board=Image.new('RGB',(sz*2+6,(h+6)*(len(cell)//2)-6),(46,53,58))
    for i,frame in enumerate(cell):
        board.paste(frame,((i%2)*(sz+6),(i//2)*(h+6)))
    root=OUT/'daybreak';root.mkdir(exist_ok=True)
    dest=root/(key+'.jpg')
    board.save(dest,quality=95,subsampling=0)
    print(dest)
if __name__=='__main__':
    if sys.argv[1]=='check':check()
    else:proof(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),sys.argv[4] if len(sys.argv)>4 else 'paint')
