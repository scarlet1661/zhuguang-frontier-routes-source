"""Fast per-axis regression; compiles the selected methods, no game process or settings access."""
from pathlib import Path
import hashlib, json, os, subprocess, tempfile
import look302

LAB=Path(__file__).resolve().parents[3]
OUT=LAB/'Automation/Evidence/K01FirstHaul'
BASE=OUT/'crossing301-play'
NATIVE=r"""
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <map>
#include <fstream>
#define TEXT(x) x
using int32=int;
using TCHAR=char;
struct File {bool IsEmpty()const{return false;}} GGameUserSettingsIni;
struct Store {
    std::map<std::string,int> ints;
    int writes=0;
    bool GetInt(const char*,const char* k,int& n,File){if(!ints.count(k))return false;n=ints[k];return true;}
    bool GetBool(const char* g,const char* k,bool& b,File f){int n;if(!GetInt(g,k,n,f))return false;b=n!=0;return true;}
    void SetInt(const char*,const char* k,int n,File){ints[k]=n;}
    void SetBool(const char*,const char* k,bool b,File){ints[k]=b;}
    bool disk=false;
    void Load(){
        disk=true;
        std::ifstream f("synthetic.ini");
        std::string line;
        while(std::getline(f,line)){
            const auto i=line.find('=');
            if(i!=std::string::npos)ints.emplace(line.substr(0,i),std::stoi(line.substr(i+1)));
        }
    }
    void Flush(bool,File){
        ++writes;
        if(!disk)return;
        std::ofstream f("synthetic.ini");
        for(const auto& [k,n]:ints)f<<k<<"="<<n<<"\n";
        f.close();if(!f)std::abort();
    }
} config,*GConfig=&config;
struct FMath {
    static int RoundToInt(float n){return (int)std::round(n);}
    static bool IsFinite(float n){return std::isfinite(n);}
    template<class V,class S>static auto Clamp(V v,S a,S b){return std::clamp((S)v,a,b);}
    static double Cos(double x){return cos(x);}static double Sin(double x){return sin(x);}
    static double Asin(double x){return asin(x);}static double Atan2(double y,double x){return atan2(y,x);}
};
struct FVector {double X=1,Y=0,Z=0;};
struct FRotator {double Yaw=0,Pitch=0,Roll=0;static double NormalizeAxis(double x){return remainder(x,360.);}};
struct APlayerController {
    FRotator r;
    FRotator GetControlRotation(){return r;}
    void SetControlRotation(FRotator x){r=x;}
};
template<class T>T* Cast(T* x){return x;}
struct Body {
    APlayerController pc;
    APlayerController* GetController(){return &pc;}
    bool External=false,Seated=false,Menu=false,ScreenFocused=false,FlightCameraCandidate=true;
    float OrbitYaw=0,Elevation=0;
    struct Orb {FVector Direction; void Drag(FVector v){Direction=v;}} FlightOrbit;
    void ApplyLookDelta(float,float,bool);
    void Old(float,float,bool);
    double x(){return External?OrbitYaw:pc.r.Yaw;}
    double y(){return External?Elevation:pc.r.Pitch;}
};
"""
TEST=r"""
#define CHECK(x) do{if(!(x)){printf("failed %d\n",__LINE__);return 1;}}while(0)
int main(int argc,char** argv){
    if(argc==2){
        using namespace WFLook302;
        const std::string op=argv[1];
        GConfig=nullptr;
        CHECK(Rate(0)==100&&!Local().Loaded);
        config.Load();GConfig=&config;
        CHECK(std::string(FPreferences::Group)=="WayfarerLook");
        if(op=="slide"){
            for(int i=25;i<=250;++i)Slide(0,float(i));
            Slide(0,52.49f);CHECK(Rate(0)==50);
            Slide(0,52.5f);CHECK(Rate(0)==55);
            Slide(0,NAN);Slide(0,INFINITY);Slide(-1,105.f);Slide(3,90.f);CHECK(Rate(0)==55);
            Slide(0,-100.f);Slide(1,999.f);Slide(2,74.f);
            CHECK(Rate(0)==25&&Rate(1)==250&&Rate(2)==75&&config.writes==0);
            CHECK(Commit()&&config.writes==1&&!Commit()&&config.writes==1);
            Slide(0,24.f);CHECK(!Commit());
        }else if(op=="write"){
            CHECK(Rate(0)==100&&Rate(1)==100&&Rate(2)==100);
            Edit(0,-1);Edit(1,1);Edit(1,1);Edit(2,0);
            CHECK(config.writes==4);
        }else if(op=="verify"){
            CHECK(Rate(0)==95&&Rate(1)==110&&Rate(2)==100);
            CHECK(!Flipped(0)&&!Flipped(1)&&Flipped(2));
            Body b;
            for(int i:{0,1,2,1,0,2,0}){
                b.External=i==2;b.Seated=i!=0;
                const double x=b.x(),y=b.y();
                b.ApplyLookDelta(4,2,true);
                const double gain=i==0?.95:i==1?1.1:1.;
                CHECK(fabs((b.x()-x)-(i==2?-.1:8.8)*gain)<.00001);
                CHECK(fabs((b.y()-y)-(i==2?-.05:4.4)*gain)<.00001);
            }
            CHECK(config.writes==0);
        }else if(op=="damaged"){
            CHECK(Rate(0)==100&&Rate(1)==110&&Rate(2)==100&&Flipped(2));
            CHECK(config.writes==0);
        }else if(op=="reset"){
            Edit(-1,0);CHECK(config.writes==1);
        }else if(op=="defaults"){
            for(int i=0;i<3;++i)CHECK(Rate(i)==100&&!Flipped(i));
            CHECK(config.writes==0);
        }else return 1;
        return 0;
    }
    using namespace WFLook302;
    int n=0;double error=0.;double points[3][3][2]{};
    CHECK(Rate(0)==100&&Rate(1)==100&&Rate(2)==100&&!Flipped(0)&&config.writes==0);
    for(int mode=0;mode<3;++mode){
        Edit(-1,0);
        for(int step=0;step<18;++step)Edit(mode,-1);
        CHECK(Rate(mode)==25);
        for(int p=25;p<=250;p+=5){
            for(int inv=0;inv<2;++inv){
                if(inv)Edit(mode,0);
                Local()=FPreferences{};
                CHECK(Rate(mode)==p&&Flipped(mode)==bool(inv));
                CHECK(Rate((mode+1)%3)==100&&!Flipped((mode+1)%3));
                for(int gate=0;gate<4;++gate)for(int sign:{-1,1}){
                    Body a;a.External=mode==2;a.Seated=mode!=0;
                    a.Menu=gate==1;a.ScreenFocused=gate==2;bool drag=gate!=3;
                    Body b=a;
                    a.Old(sign*4,sign*2,drag);b.ApplyLookDelta(sign*4,sign*2,drag);
                    bool moves=!a.Menu&&!a.ScreenFocused&&(drag||mode==0);
                    double x=moves?sign*(mode==2?-.1:8.8):0;
                    double y=moves?sign*(mode==2?.05:4.4):0;
                    CHECK(fabs(a.x()-x)<1e-5&&fabs(a.y()-y)<1e-5);
                    if(moves){
                        error=std::max(error,fabs(b.x()/(x*p*.01)-1));
                        error=std::max(error,fabs(b.y()/(y*p*(inv?-.01:.01))-1));
                    }else CHECK(b.x()==0&&b.y()==0);
                    CHECK(error<.0001);
                    if(gate==0&&sign==1&&((p==100&&!inv)||p==50)){
                        const int j=p==100?0:inv?2:1;
                        const double deg=mode==2?180./acos(-1.):1.;
                        points[mode][j][0]=b.x()*deg;points[mode][j][1]=b.y()*deg;
                    }
                    ++n;
                }
                if(inv)Edit(mode,0);
            }
            Edit(mode,1);
        }
        CHECK(Rate(mode)==250);
    }
    for(int v:{-1,0,24,28,252,99999}){
        config.ints["WalkRate"]=v;Local()=FPreferences{};CHECK(Rate(0)==100);
    }
    Edit(-1,0);Local()=FPreferences{};
    for(int i=0;i<3;++i)CHECK(Rate(i)==100&&!Flipped(i));
    for(int i=0;i<3;++i)for(int sign:{-1,1}){
        Body b;b.Seated=i!=0;b.External=i==2;
        b.ApplyLookDelta(0,sign*500,true);
        CHECK(fabs(b.y()-sign*(i==2?1.25:77.))<.00001);
        b.ApplyLookDelta(0,-sign*2,true);
        CHECK(fabs(b.y()-sign*(i==2?1.20:72.6))<.00001);
    }
    printf("{\"pairs\":%d,\"max_relative_error\":%.12f,\"limits\":true,\"reset\":true,\"invalid\":6,\"pitchStops\":6,\"degrees\":[",n,error);
    for(int i=0;i<3;++i)for(int j=0;j<3;++j)
        printf("%s[%.9f,%.9f]",i+j?",":"",points[i][j][0],points[i][j][1]);
    puts("]}");
}
"""
def selected():
    f=Path(__file__).resolve().parent
    def src(key):return (BASE/'selection'/key).read_text('utf-8-sig')
    rows={}
    def change(s,*pairs):
        name='Wayfarer'+s
        t=src(name)
        for a,b in pairs:
            assert t.count(a)==1,a
            t=t.replace(a,b)
        rows[name]=t
    look302.install(change,src,lambda s:(f/s).read_text('utf-8-sig').strip()+'\n')
    name='WayfarerCharacter.cpp'
    base=src(name);new=rows[name]
    def method(s):
        return s[s.index('void AWayfarerCharacter::ApplyLookDelta'):s.index('void AWayfarerCharacter::Tick(float Dt)')].replace('AWayfarerCharacter::','Body::')
    pref=new[new.index('namespace WFLook302'):new.index('#include "WayfarerCabinPresentation.h"')]
    return NATIVE+pref+method(base).replace('Body::ApplyLookDelta','Body::Old')+method(new)+TEST,rows
def run():
    assert __debug__
    source,rows=selected()
    pf=Path(os.environ['ProgramFiles(x86)'])
    vs=sorted((pf/'Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC').glob('*/bin/Hostx64/x64/cl.exe'))[-1].parents[3]
    sdk=pf/'Windows Kits/10'
    v=sorted((sdk/'Include').glob('*/ucrt/math.h'))[-1].parents[1].name
    cl=vs/'bin/Hostx64/x64/cl.exe'
    inc=[vs/'include',sdk/'Include'/v/'ucrt',sdk/'Include'/v/'shared',sdk/'Include'/v/'um']
    libs=[vs/'lib/x64',sdk/'Lib'/v/'ucrt/x64',sdk/'Lib'/v/'um/x64']
    with tempfile.TemporaryDirectory(dir=OUT,prefix='angle-') as d:
        p=Path(d)
        (p/'input.cpp').write_text(source,'utf8')
        opts=dict(cwd=p,timeout=50,creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.run([cl,'/nologo','/MT','/std:c++20','/utf-8','/EHsc',*('/I'+str(a) for a in inc),
                        'input.cpp','/link',*('/LIBPATH:'+str(a) for a in libs)],check=True,**opts)
        result=json.loads(subprocess.check_output([p/'input.exe'],**opts))
        ini=p/'synthetic.ini'
        def reopen(action):
            subprocess.run([p/'input.exe',action],check=True,**opts)
            return dict(line.split('=',1) for line in ini.read_text().splitlines())
        ini.write_text('ExistingOption=57\\n')
        original={'ExistingOption':'57','WalkRate':'95','SeatRate':'110','OrbitRate':'100',
                  'WalkInvertY':'0','SeatInvertY':'0','OrbitInvertY':'1'}
        assert reopen('write')==original
        assert reopen('verify')==original
        ini.write_text(ini.read_text().replace('WalkRate=95','WalkRate=29').replace('OrbitRate=100','Other=73'))
        damaged={k:v for k,v in original.items() if k!='OrbitRate'}
        assert reopen('damaged')==dict(damaged,WalkRate='29',Other='73')
        normal={k:('100' if k.endswith('Rate') else '0') for k in original}
        normal.update(ExistingOption='57',Other='73')
        assert reopen('reset')==normal and reopen('defaults')==normal
        assert reopen('slide')==dict(normal,WalkRate='25',SeatRate='250',OrbitRate='75')
        assert reopen('reset')==normal
        result['diskAdapter']={'processes':7,'alternatingViews':7,'unrelatedOptionsPreserved':True,
                               'sweep':[25,250],'flushesBeforeRelease':0,'flushesOnCommit':1}
    assert result['pairs']==3*46*2*4*2 and len(result['degrees'])==9
    result.update(scope='301 and 302 production ApplyLookDelta bodies, standalone MSVC, simulated controller and config',
                  files={k:hashlib.sha256(t.encode()).hexdigest() for k,t in rows.items()})
    target=OUT/'tests/views302-native'
    target.mkdir(exist_ok=True)
    (target/'result.json').write_text(json.dumps(result,indent=2),'utf8')
    print(result)
if __name__=='__main__':run()
