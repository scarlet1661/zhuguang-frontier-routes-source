"""Compile the selected berth emitter for a same-source sight line study and cadence tests."""
from pathlib import Path
import sys, json, io, hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import orbit_verify as ov, sun_print
from sun_print import eye
from transfer406 import fit

def material(part):
    return (here/part).read_text('utf-8-sig').strip()+'\n'
def scene(version):
    base=ov.OUT/(version+'-play')
    path=base/'selection/WayfarerHangarSigns.cpp'
    manifest=json.loads((base/'inputs.json').read_text('utf-8-sig'))
    assert [v for k,v in manifest['inputs'].items() if k.endswith('/WayfarerHangarSigns.cpp')]==[ov.digest(path)]
    s=path.read_text('utf-8-sig')
    a=s.index('struct OrbitPier{')
    entry=s[a:s.index('\n};',a)+3]
    if 'struct Transfer406:'not in s:
        old,new=fit(s,material)
        s=s.replace(old,new)
    body=entry+'\nusing uint32=unsigned int;\n'+s[s.index('struct Mill63:OrbitPier'):s.index('struct Works63{')]
    return body
def cpp():
    return '#include <algorithm>\n'+ov.cpp().replace('struct FMath {','struct FMath { static int Clamp(int x,int l,int h){return std::clamp(x,l,h);}')
def frames(v,target):
    body=scene(v)
    sun_print.compile_dump=lambda s,optimize=False:ov.compile_dump(cpp()+s,optimize=optimize,standalone=True,seconds=82)
    pose='''
    for(int i=0;i<5;i++){
        const double sec[]={0.,1.79,3.86,7.94,0.};
        Line63 f; f.Online=true;f.World=true;f.Pilots=4;f.Free=34;f.Shift=2;f.Short=12;
        Cycle406 c;c.see(f,true);f.Shift++;
        if(i>0&&i<4){f.Fed=12;f.Made=18;f.Kept=6;f.Ready=4;}
        if(i==4){f.Free=108;f.Blocked=true;f.Ready=12;}
        c.see(f,true);c.tick(sec[i]);
        Metal S,T,U,V,B,G[6];Transfer406 D(S);
        lineShell(S,f);
        const int ore=c.on()?c.waiting():f.Ready;
        if(!c.on())f.Ready=0;
        if(i>0&&i<4)f.Free+=12;
        f.Free-=c.heldBack();
        lineLoad(S,f);
        for(int j=0;j<6;j++){D.gear(j,D.hub(j));D.ram(j,Mill63::Throw*FMath::Sin(Mill63::tip(j)+c.stroke()*2.*UE_PI));}
        Transfer406(T).pallet();Transfer406(U).forks();
        if(c.outgoing())Transfer406(V).orders(c.Made,c.Kept);else Transfer406(V).feed(ore);
        auto take=[&](Metal& W,double x,double y,double z){
            for(int j=0;j<Count;j++){
                auto& b=W.Sections[j];for(int k=0;k<b.Vertex.Num();k++)b.Vertex[k]=b.Vertex[k]+V3(90.*i+x,y,z)*100.;
            }
            stock(W);
        };
        take(S,0.,0.,0.);take(T,c.x(),0.,c.z());take(U,0.,0.,c.z());take(V,c.x(),0.,c.z());
        for(int j=0;j<6;j++){
            Transfer406(G[j]).shutter(j%3);
            const double h=j<3?c.front(f.Blocked):c.rear(f.Blocked);
            take(G[j],j<3?0.:-Transfer406::Stroke,0.,.692*(1+j%3)*h);
        }
    }
'''
    cameras=[eye(90*i+7.25,0,1.11,90*i+28.61,-20.67,2.,23) for i in range(5)]
    cameras+=[eye(298.1,-9.06,.29,299.27,-20.38,2.1,62)]
    imgs=sun_print.artwork(cameras,body,pose,width=576,aa=1,star=(-.42,.64,.65))
    out=Image.new('RGB',(1176,1076),'#0b141a')
    d=ImageDraw.Draw(out)
    labels=['01    停料　空托盘在上位','02    进料　料盘沿立架下降','03    合闸　压制时隔开滑台','04    出件　整组成品向左横移','05    满仓　两端闭锁','04    同一时刻　步行侧']
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
    for i,im in enumerate(imgs):
        x=8+i%2*584;y=8+i//2*354
        out.paste(im,(x,y))
        d.text((x+5,y+325),labels[i],font=font,fill='#d7ede8')
    target=Path(target).resolve()
    assert not target.exists()
    out.save(target)
    print(hashlib.sha256(body.encode()).hexdigest())

def check(version,target):
    native=scene(version)
    src=native+ov.DUMP+r'''
#define REQUIRE(cond) if(!(cond)){printf("failed at %d\n",__LINE__);return 8;}
int main(){
    if(fopen_s(&outFile,"scan.bin","wb"))return 9;
    Line63 f;f.World=true;f.Online=true;f.Shift=37;
    Cycle406 c;
    f.Fed=12;f.Made=18;f.Kept=6;
    c.see(f,true);REQUIRE(!c.on()); // no delivery replay on arrival
    f.Shift+=3;c.see(f,true);REQUIRE(!c.on());
    f.Shift++;c.see(f,false);c.see(f,true);REQUIRE(!c.on());
    f.Shift++;f.Blocked=true;c.see(f,true);REQUIRE(!c.on());
    f.Blocked=false;c.see(f,true);REQUIRE(!c.on());
    f.Shift++;f.Made=19;c.see(f,true);REQUIRE(!c.on());
    f.Shift++;f.Made=18;f.Kept=19;c.see(f,true);REQUIRE(!c.on());
    int laps=0;
    for(int n=1;n<=6;n++)for(int kept=0;kept<=3*n;kept++){
        f.Kept=kept;f.Fed=2*n;f.Made=3*n;f.Shift++;c.see(f,true);
        REQUIRE(c.on()&&c.Played==++laps);
        for(int j=0;j<1810;j++){
            c.see(f,true);
            REQUIRE(c.Played==laps);
            const double a=c.Age,x=c.x(),z=c.z(),b=c.front(false),r=c.rear(false);
            REQUIRE(x>=-5.240001&&x<=0.&&z>=0.&&z<=3.160001);
            REQUIRE(z==0.||x==0.);
            REQUIRE(x==0.||b==0.);REQUIRE(r==0.||x<=-5.239999);
            REQUIRE(!c.outgoing()||z==0.);
            if(c.on()){
                REQUIRE(c.Feed==2*n&&c.Made==3*n&&c.Kept==kept);
                REQUIRE(c.waiting()==(a<3.92?2*n:0));
                REQUIRE(c.heldBack()==(a<10.99?3*n-kept:0));
                if(a>3.85&&a<4.0){REQUIRE(b==1.);}
                if(a>10.90&&a<11.10){REQUIRE(r==1.);}
            }
            c.tick(.01);
        }
        REQUIRE(!c.on()&&c.Age==0.&&c.Played==laps&&c.x()==0.&&c.z()==3.16);
    }
    REQUIRE(laps==69);
    Metal a,b,d,e,h,g;
    lineShell(a,f);lineLoad(a,f);
    Transfer406(b).pallet();Transfer406(d).feed(12);Transfer406(e).orders(18,6);
    Transfer406(h).forks();for(int i=0;i<3;i++)Transfer406(g).shutter(i);
    emit(a);emit(b);emit(d);emit(e);emit(h);emit(g);
    return fclose(outFile);
}
'''
    data=io.BytesIO(ov.compile_dump(cpp()+src,standalone=True))
    wall,pallet,feed,products,lift,guards=[ov.read(data)for k in range(6)]
    assert not data.read()
    def bounds(t):return np.stack([t.min((0,1)),t.max((0,1))])
    def hit(a,boxes):
        return (np.minimum(a[1],boxes[1])-np.maximum(a[0],boxes[0])>1.e-6).all(-1)
    # For the longitudinal and vertical sweeps, even the conservative bounds
    # of individual surrounding faces must be outside the occupied corridor.
    vertical=bounds(np.concatenate([pallet,feed]))
    vertical[1,2]+=3.16
    horizontal=bounds(np.concatenate([pallet,products]))
    horizontal[0,0]-=5.24
    surface=np.stack([wall.min(1),wall.max(1)])
    for path in [vertical,horizontal]:
        # Use correctly expanded plane intervals, including zero-thickness faces.
        inside=((surface[1]>path[0]+1.e-6)&(surface[0]<path[1]-1.e-6)).all(-1)
        if np.any(inside):
            raise AssertionError((inside.sum(),surface[:,inside,:][:,:4,:]))
        assert not hit(path,bounds(guards))
    assert np.isclose(bounds(lift)[1,2],.585)
    assert np.isclose(bounds(pallet)[0,2],.315)
    gap=round((bounds(guards)[0,1]-horizontal[1,1])*1000,2)
    assert gap>=34.9 and len(feed)>0 and len(products)>0
    target=Path(target).resolve()
    assert not target.exists()
    result=dict(version=version,source=hashlib.sha256(native.encode()).hexdigest(),cycles=69,
                samples=69*1810,blockedAndInvalid=6,shield_mm=gap,
                occupied=[vertical.tolist(),horizontal.tolist()],staticTriangles=len(wall),pressTriangles=len(pallet)+len(feed)+len(products)+len(lift)+len(guards))
    target.write_text(json.dumps(result,indent=1),'utf-8')
    print(result)

if __name__=='__main__':
    if sys.argv[1]=='preview':frames(sys.argv[2],sys.argv[3])
    else:check(sys.argv[2],sys.argv[3])
