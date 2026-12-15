"""Offline geometry tests for FirstHaul. Run the actual station mesh emitters.
Distance in metres. This is a geometry check; the renderer and overlap
responses are independently exercised in the observation client.
"""
import os,hashlib,subprocess,tempfile,sys,io
import numpy as np
from pathlib import Path
from isolate import HERE,LAB,OUT,store,digest

VS=Path('C:/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC/14.44.35207')
SDK=Path('C:/Program Files (x86)/Windows Kits/10')
SET='10.0.22621.0'
ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-firsthaul-uplink-06'
def cpp():
    shim=ROOT/'source/ue_stub.h'
    assert digest(shim)=='c323fbbcd9e8fc7f1cc06a429bd04f5bdb32f68602b77f301c946aedef3b6f39'
    h=shim.read_text('utf8').replace('#pragma once','')
    h=h.replace('struct FMath {','''struct FMath {
    static double Asin(double x){return std::asin(x);}
    static double Frac(double x){return x-std::trunc(x);}
    static double DegreesToRadians(double x){return x*UE_PI/180.;}
    static double Sqrt(double x){return std::sqrt(x);}''')
    h=h.replace('FVector2D() = default;', '''FVector2D() = default;
    FVector2D operator*(double p) const {return {X*p,Y*p};}
    FVector2D operator-(const FVector2D& p) const {return {X-p.X,Y-p.Y};}
    FVector2D& operator+=(const FVector2D& p){X+=p.X;Y+=p.Y;return *this;}''')
    h=h.replace('    double Length()', '''    static double Distance(FVector a,FVector b){return (a-b).Size();}
    static double Dist(FVector a,FVector b){return (a-b).Size();}
    double Length()''')
    from foundry import mill
    def one(src,a,b):
        if src.count(a)!=1:raise ValueError(a)
        return src.replace(a,b)
    load=lambda f:(HERE/f).read_text('utf8')
    a=mill(load('berth_skin.inl'),load,one)
    h+=a[a.index('using V2=FVector2D;'):a.index('    UProceduralMeshComponent* mount(')]+'};\n'
    return h

def compile_dump(body,optimize=False,*,seconds=45,standalone=False):
    with tempfile.TemporaryDirectory(prefix='ZG-Aperture-') as tmp:
        tmp=Path(tmp).resolve()
        env=dict(os.environ)
        env['INCLUDE']=';'.join([str(VS/'include')]+[str(SDK/'Include'/SET/k) for k in ['ucrt','um','shared']])
        env['LIB']=';'.join([str(VS/'lib/x64')]+[str(SDK/'Lib'/SET/k/'x64') for k in ['ucrt','um']])
        cl=VS/'bin/Hostx64/x64/cl.exe'
        env['PATH']=str(cl.parent)+';'+env['PATH']
        (tmp/'check.cpp').write_text(body if standalone else cpp()+body,'utf8')
        for cmd in ([cl,'/nologo','/std:c++20','/O2' if optimize else '/Od','/EHsc','/utf-8','check.cpp','/Fe:measure.exe'],
                   [tmp/'measure.exe']):
            p=subprocess.run(cmd,cwd=tmp,creationflags=subprocess.CREATE_NO_WINDOW,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=seconds)
            if p.returncode:raise RuntimeError(p.stdout.decode('utf8','replace')[-2700:])
        return (tmp/'scan.bin').read_bytes()

DUMP="""
static FILE* outFile;
static int NF(const Metal& M){
    int f=0;for(int i=0;i<Count;i++)f+=M.Sections[i].Face.Num()/3;
    return f;
}
static void emit(const Metal& M){
    for(int k=0;k<Count;k++){
        const Batch& B=M.Sections[k];
        int n=B.Face.Num();
        fwrite(&n,4,1,outFile);
        for(int v:B.Face){
            V3 p=B.Vertex[v]*.01;
            fwrite(&p,8,3,outFile);
        }
    }
}
"""
def read(buf):
    data=[]
    for k in range(9):
        n=int.from_bytes(buf.read(4),'little')
        a=np.frombuffer(buf.read(n*24),'<f8').reshape(-1,3,3)
        data.append(a)
    return np.concatenate(data) if data else None

def aabb(t,lo,hi):
    return ((t.max(1)>lo)&(t.min(1)<hi)).all(1)

def cut(t,lo,hi):
    # Six half-spaces, clip candidate triangles against the open volume.
    mask=aabb(t,lo,hi)
    indices=np.nonzero(mask)[0]
    for j in indices:
        pts=list(t[j])
        for d in range(3):
            for v,sgn in ((lo[d],1),(hi[d],-1)):
                out=[]
                for x,y in zip(pts,pts[1:]+pts[:1]):
                    u=(x[d]-v)*sgn;w=(y[d]-v)*sgn
                    if u>0.:out.append(x)
                    if (u>0.)!=(w>0.):out.append(x+u/(u-w)*(y-x))
                pts=out
        if len(pts)<3:mask[j]=False
    return mask

def extent(t):
    if not len(t):return None
    return [t.min((0,1)).round(4).tolist(),t.max((0,1)).round(4).tolist()]

def measure(t):
    normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    assert np.isfinite(t).all()
    out={'triangles':len(t),'degenerate':int((np.linalg.norm(normals,axis=1)<1.e-10).sum()),'box':extent(t)}
    zones=[
        ('hold',[-48.,-23.999,-1.6299],[48.,23.999,21.999]),
        ('front',[48.,-25.9,-10.],[310.,25.9,30.]),
        ('roof',[-48.,-23.999,22.0],[48.,23.999,23.099]),
        ('pan',[-48.,-23.999,-2.83],[48.,23.999,-1.63]),
        ('fixedSkin',[-48.59,-23.99,-2.74],[48.58,23.99,22.91])]
    for name,l,h in zones:
        hits=cut(t,l,h);out[name]=[int(hits.sum()),extent(t[hits])]
    return out

def three(source):
    s=(HERE/source).read_text('utf8')
    prog=s+DUMP+"""
int main(){
    if(fopen_s(&outFile,"scan.bin","wb")!=0)return 3;
    for(int k=0;k<=3;k++){
        Metal M;
        OrbitPier Y(M);
        Y.backplane();
        if(k==1)Y.spindle();
        if(k==2)Y.arc();
        if(k==3)Y.cluster();
        emit(M);
    }
    return fclose(outFile);
}"""
    buf=io.BytesIO(compile_dump(prog))
    answer=dict(source=digest(HERE/source))
    for k in ['joint','spire','ring','branch']:
        answer[k]=measure(read(buf))
        print(k,answer[k])
    assert not buf.read(1)
    return answer

if __name__=='__main__':
    out=three(sys.argv[1] if len(sys.argv)>1 else 'orbital_pier.inl')
    store(OUT/('islands-'+out['source'][:10]+'.json'),out)
