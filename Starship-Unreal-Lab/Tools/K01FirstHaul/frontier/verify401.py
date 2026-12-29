"""T0023. MSVC reads the same gauge as the instrument. Compare to every source
vertex in an independent orthogonal transform. No flight, no profile required."""
import os,sys,json,math,hashlib
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent)]
import numpy as np
from orbit_verify import compile_dump
from survey401 import P,anchors,c
def turn(y,p,r):
    y,p,r=map(math.radians,(y,p,r))
    cy,cp,cr=map(math.cos,(y,p,r))
    sy,sp,sr=map(math.sin,(y,p,r))
    return np.array([[cy,-sy,0],[sy,cy,0],[0,0,1]])@np.array([[cp,0,-sp],[0,1,0],[sp,0,cp]])@np.array([[1,0,0],[0,cr,sr],[0,-sr,cr]])
fixed=[
    ('port',7.,-1.32,0.,0.,0.,1.),
    ('mid',7.,0.,0.,0.,0.,1.),
    ('starboard',7.,1.32,0.,0.,0.,1.),
    ('yaw',7.,.52,10.,0.,0.,1.),
    ('foreshortened',7.,-.52,-10.,0.,0.,1.),
    ('touch',0.,0.,0.,0.,0.,1.),
    ('past',-1.35,.28,-2.,0.,0.,1.),
    ('door',56.,0.,0.,0.,0.,1.),
    ('front',36.51,0.,0.,0.,0.,1.),
    ('inside',36.45,0.,0.,0.,0.,1.),
    ('partial',49.,.45,0.,0.,0.,.5),
    ('sealed',61.,-1.,-6.,0.,0.,0.),
    ('roll',29.,-.42,7.,6.,-15.,1.),
    ('clear',58.,-.2,31.,-10.,8.,1.)]
def cases():
    yield from fixed
    rng=np.random.default_rng(401)
    for j in range(120):
        yield ('sample%d'%j,*rng.uniform([-1,-2.5,-62,-30,-36,.25],[80,2.5,62,30,36,1]))
def pose(x,y,a,p,r,g):
    mat=turn(a,p,r)
    return '{{%.12f,%.12f,0},'% (x,y)+','.join('{%.14f,%.14f,%.14f}'%tuple(q)for q in mat.T)+',%.12f}'%g
def build(cases):
    tip=(here/'support401.inl').read_text('utf8')
    body=(here/'gauge401.inl').read_text('utf8').replace('/* profile */',tip)
    clock=(here/'clock402.inl').read_text('utf8')
    body+='\nnamespace WFBacking401 {\n'+clock+'\n}\n'
    return compile_dump('#include <cstdio>\n#include <cmath>\n#include <initializer_list>\n'+body+'\nusing namespace WFBacking401;\nFrame all[]={\n'+',\n'.join(pose(*v[1:])for v in cases)+'\n};\n'+r"""
int main(){
    auto out=fopen("scan.bin","wb");
    for(const auto& a:all){
        const auto b=Solve(a);if(!b.Valid)return 2;
        fprintf(out,"%d %.8f %.8f %.8f %.8f %d %.7f %.7f %.7f %.7f %.7f\n",int(b.Door),b.Left,b.Right,b.Tail,b.ToStop,b.Near,b.LeftX,b.RightX,b.AftY,b.AftLeft,b.AftRight);
    }
    auto f=all[1];
    f.Up.Z=-1;if(Solve(f).Valid)return 3;
    f=all[1];f.Right.Y=-1;if(Solve(f).Valid)return 4;
    f=all[1];f.At.X=NAN;if(Solve(f).Valid)return 5;
    f=all[1];f.Aperture=NAN;if(Solve(f).Valid)return 6;
    f=all[1];f.Forward.X=0.;if(Solve(f).Valid)return 7;
    f=all[1];f.Up.Y=NAN;if(Solve(f).Valid)return 8;
    Motion m;auto b=Solve(all[1]);
    m.Sample(b,.04);if(m.Ready)return 9;
    for(double goal:{0.,1.5,-3.,0.,.25}){
        for(int i=0;i<3;++i){b.ToStop-=goal*.041;m.Sample(b,.041);}
        if(!m.Ready||fabs(m.Rate-goal)>1.e-6)return 10;
    }
    m.Sample({},.08);if(m.Ready||m.Started)return 11;
    m.Sample(b,.08);m.Sample(b,.41);if(m.Ready||m.Started)return 12;
    m.Sample(b,.08);b.ToStop+=200;m.Sample(b,.15);if(m.Ready)return 13;
    // The pilot moves on 20 ms ticks, the screen updates on rendered frames.
    // Force hitches, repeated samples and an interrupted clock.
    int jitter[]={9,40,13,7,33,10,45,36,5,23,14,66,10,9,93,16,12};
    for(double v:{1.5,-1.5,0.,17.5}){
        Navigation402 n;
        auto g=Solve(all[0]);
        g.ToStop=155.;
        n.At(g,0.,.02);
        int sum=0,settled=0;
        float z=155.f;
        for(int i=0;i<164;i++){
            const auto dt=jitter[i%17];
            int old=sum/20;
            sum+=dt;
            for(int k=old;k<sum/20;k++)z-=float(v*.02);
            g.ToStop=z;
            n.At(g,(sum/20)*double(.02f),.001*dt);
            if(n.Ready){
                if(fabs(n.Rate-v)>.001)return 14;
                ++settled;
            }
        }
        if(settled<145)return 15;
        n.At(g,0.,.02);if(n.Ready)return 16;
        n.At(g,.18,.18);if(!n.Ready)return 17;
        for(int k=0;k<5;k++)n.At(g,.18,.1);
        if(n.Ready)return 18;
        n.At(g,-1.,.02);if(n.Ready||n.Started)return 19;
    }
    fclose(out);
}
""",standalone=True,optimize=True)
def run():
    pts=list(cases())
    result=build(pts).decode().splitlines()
    assert len(result)==len(pts)
    maxerr=0.;examples={}
    for (name,x,y,a,p,r,g),line in zip(pts,result):
        actual=np.array(list(map(float,line.split())))
        M=turn(a,p,r)
        xx=P@M[0]+x
        yy=P@M[1]+y
        door=xx.max()>=47.3
        half=min(14.,14.2*(3*g**2-2*g**3))if door else 8.46
        expected=[half+float(yy.min()),half-float(yy.max()),13.46+float(xx.min()),x]
        nearest=int(np.argmin(expected[:2 if door else 3]))
        err=float(np.max(abs(actual[1:5]-expected)))
        assert err<.010 and actual[0]==door and actual[5]==(-1,1,0)[nearest],(name,expected,actual.tolist(),err)
        maxerr=max(err,maxerr)
        if not name.startswith('sample'):
            examples[name]=dict(left=expected[0],right=expected[1],tail=expected[2],stop=x,
                 nearest=('left','right','tail')[nearest],projection=actual.tolist(),error=err)
    assert examples['port']['nearest']=='left' and examples['starboard']['nearest']=='right'
    assert examples['yaw']['nearest']=='left' and examples['foreshortened']['nearest']=='right'
    assert examples['touch']['nearest']=='tail' and examples['past']['tail']<0
    return dict(vertexCount=len(P),source=c['web'],cpp=hashlib.sha256((here/'gauge401.inl').read_bytes()).hexdigest(),
                survey=anchors,poses=len(pts),worstMetres=maxerr,examples=examples,invalid=6,rateCases=8,jitterFrames=656,clock402=hashlib.sha256((here/'clock402.inl').read_bytes()).hexdigest())
if __name__=='__main__':print(json.dumps(run(),ensure_ascii=False))
