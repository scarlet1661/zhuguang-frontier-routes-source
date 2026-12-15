"""Run the compiled quay motion, write/retry control and mix envelope without a flight.
The dock, I/O fail points and crew are fixtures. Use the real client for application
of the pose, liveness across a process restart, and the actual mixed audio.
"""
import json,sys
from orbit_verify import compile_dump,OUT,HERE,store
from assemble import patch
from intake_lane import install

def build(version):
    src=OUT/(version+'-play')/'selection'
    def read(k):return (src/k).read_text('utf-8-sig')
    work={}
    if version=='crossing173':
        install(read,work.__setitem__,lambda name:(HERE/name).read_text('utf8'),patch)
    else:
        work={name:read(name) for name in ['WayfarerCargo.cpp','WayfarerCargo.h','WayfarerGameplay.cpp','WayfarerGameRuntime.cpp']}
    def span(t,start,end):
        a=t.index(start)
        return t[a:t.index(end,a)]
    cr=work['WayfarerCargo.cpp']
    h=work['WayfarerCargo.h']
    g=work['WayfarerGameplay.cpp']
    m=work['WayfarerGameRuntime.cpp']
    assert 'Trial.MapReturnClock(AtTime,false)' in cr and 'MapReturnClock(ReturnClock,true)' in cr
    assert 'StoredOnRack() const {return ReceivedThisBatch()-FeedingRack();}' in h
    assert 'Q=Rush.pressure(.999918f,.050f), Brake=Decel.pressure(.999937f,.096f)' in m
    proof=TEST
    mark='void FWayfarerGameplay::TickCargo('
    if 'int FWayfarerGameplay::UnpostedAtRack() const' in g:
        mark='int FWayfarerGameplay::UnpostedAtRack() const'
        proof=proof.replace('auto reopen=g;', 'CHECK(g.UnpostedAtRack()==4 && box.StoredOnRack()-g.UnpostedAtRack()==8);auto reopen=g;')
        proof=proof.replace('reopen.TickCargo(.02f,true);', 'CHECK(reopen.UnpostedAtRack()==4);reopen.TickCargo(.02f,true);CHECK(!reopen.UnpostedAtRack());')
        proof=proof.replace('box.advances==stopped+1);','box.advances==stopped+1);CHECK(!g.UnpostedAtRack());')
    return HEAD+span(cr,'float Clamp(float X)','TArray<FString> TradeCells(')+span(cr,'static inline float DockStroke(','inline bool IsScalePickup')+\
        span(cr,'FVector3f FWayfarerCargo::RackPosition','FVector3f FWayfarerCargo::At(')+\
        span(cr,'bool FWayfarerCargo::Occupied','void FWayfarerCargo::Machinery(')+\
        span(g,mark,'bool FWayfarerGameplay::ChooseDestination(')+\
        span(m,'struct Strike {','// Five plucked')+proof

HEAD=r"""
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <string>
#define TEXT(x) x
using int32=int;
#define CHECK(q) if(!(q)){printf("failed L%d: %s\n",__LINE__,#q);exit(2);}
struct FVector3f{
 float X=0,Y=0,Z=0;
 FVector3f operator-(FVector3f b) const {return {X-b.X,Y-b.Y,Z-b.Z};}
 FVector3f operator+(FVector3f b) const {return {X+b.X,Y+b.Y,Z+b.Z};}
 FVector3f operator*(float s) const {return {X*s,Y*s,Z*s};}
 float Size()const{return sqrtf(X*X+Y*Y+Z*Z);}
 static float Distance(FVector3f a,FVector3f b){return (b-a).Size();}
};
struct FMath{
 static float Abs(float x){return fabsf(x);}
 static float Square(float x){return x*x;}
 static float Min(float a,float b){return std::min(a,b);}
 static float Max(float a,float b){return std::max(a,b);}
 static float Clamp(float x,float a,float b){return std::clamp(x,a,b);}
 static bool IsNearlyEqual(float a,float b,float c){return Abs(a-b)<=c;}
 template<class V>static V Lerp(V a,V b,float f){return a+(b-a)*f;}
};
float Move(float a,float b,float by){return a<b?FMath::Min(a+by,b):FMath::Max(a-by,b);}
struct ReceivedCase{FVector3f Position;float BeltTime;struct{int Units;}Bay;};
struct Belt:std::vector<ReceivedCase>{int Num() const{return int(size());}};
struct FWayfarerCargo {
 static constexpr float FaceRow=17.5f,BeltSeat=.65f+3.42f;
 bool CustomRig=false,Approaching=false,Outbound=false,Last=true,Loading=true;
 bool HasReceivingDock()const{return true;}
 bool FinalReturn()const{return Last;}
 bool LoadingHere()const{return Loading&&!Outbound;}
 int FirstBatchReceipt=0;
 Belt Received;
 struct {int Slot;}Jobs[1]={{1}};
 FVector3f ReturnTail{27.5f,-1.635f,0.f},ReturnHead{};
 float ReturnStart=10.9f,ReturnEnd=.7f;
 FVector3f RackPosition(float,bool)const;
 float RackAngle(float)const;
 FVector3f Base(float t) const {
   if(t>4.9f)return t<=6.1f?FVector3f{6.44f,-1.635f,0}:FVector3f{}; // approach just above the sill is vertical
   return RackPosition(t,true);
 }
 float HeadDuration()const;
 float ReturnTime(float)const;
 bool CanRunThrough()const;
 float RunThroughStart()const;
 float ReturnDuration(bool Legacy=false)const;
 float MapReturnClock(float,bool)const;
 FVector3f ReturnPosition(float,bool Legacy=false)const;
 bool Occupied(FVector3f,FVector3f,const FVector3f*);
 int FeedingRack()const;
 int StoredOnRack()const{int n=-FeedingRack();for(int i=FirstBatchReceipt;i<Received.Num();i++)n+=Received[i].Bay.Units;return n;}
 bool TransferOutbound()const{return Outbound;}
 bool Busy()const{return true;}
 int advances=0;
 void Tick(float dt,bool enabled,const FVector3f*){if(enabled){++advances;for(auto& r:Received)r.BeltTime+=dt;}}
};
struct Book{
 int posted=0,writes=0;
 bool fail=false;
 const Book& Data()const{return *this;}
 bool PostFreight(int n){++writes;CHECK(n>posted && n<=12);if(fail)return false;posted=n;return true;}
};
namespace WFEconomy{int DueFreight(const Book& b){return 12-b.posted;}}
int I(const Book&,const char*){return 3;}
struct Note:std::string{using std::string::operator=;bool IsEmpty()const{return empty();}void Empty(){clear();}};
struct FWayfarerGameplay{
 Book Session;
 FWayfarerCargo Cargo;
 bool Blocked()const{return false;}
 FVector3f Feet;
 Note Message,CargoProgressMessage,CargoCompletionMessage;
 float IntakeRetry=0;
 int UnpostedAtRack()const;
 void TickCargo(float,bool);
};
"""
TEST=r"""
int main(){
 FWayfarerCargo c;
 const float off=.55f+6.f/1.7f,T=c.ReturnDuration(),old=c.ReturnDuration(true);
 CHECK(T<old-1.5f && T>8 && fabsf(old-10.55f)<.02f);
 float err=0,lo=8,hi=0,previous=0;int blocks=0;
 for(int i=0;i<=12000;i++){
    const float t=off+(T-off)*(float(i)/12000.f);
    const auto next=c.ReturnPosition(t);
    if(i>0){CHECK(next.X>=previous-.00001f);}
    CHECK(next.X>=6.439f&&next.X<=27.5001f&&fabsf(next.Y+1.635f)<.0001f&&next.Z==0);
    previous=next.X;
    if(t<off+1.22f)CHECK(FVector3f::Distance(next,c.ReturnPosition(t,true))<.0001f);
    const float v=(c.ReturnPosition(t+.002f).X-c.ReturnPosition(t-.002f).X)/.004f;
    hi=FMath::Max(hi,v);
    if(next.X>15.f&&next.X<20.f)lo=FMath::Min(lo,v);
    for(bool save:{false,true}){
        const float p=off+((save?T:old)-off)*(float(i)/12000.f);
        const float q=c.MapReturnClock(p,save);
        const float r=c.MapReturnClock(q,!save);
        const auto a=c.ReturnPosition(p,!save);
        err=FMath::Max(err,FVector3f::Distance(a,c.ReturnPosition(q,save)));
        err=FMath::Max(err,FVector3f::Distance(a,c.ReturnPosition(r,!save)));
    }
 }
 printf("error=%f, minscale=%f, peak=%f\n",err,lo,hi);
 CHECK(err<.00012f&&lo>5.37f&&hi<5.41f);
 CHECK(c.ReturnPosition(T).X==27.5f);
 for(float fps:{10.f,30.f,60.f,144.f}){
    FVector3f feet{17.5f,-1.635f,0.f};
    for(float t=off;t<T;t+=1.f/fps){
        auto a=c.ReturnPosition(t),b=c.ReturnPosition(t+1.f/fps);
        if(c.Occupied(a,b,&feet)){CHECK(a.X<16.4f&&b.X>=16.4f-.0001f);blocks++;break;}
    }
 }
 CHECK(blocks==4);
 c.Last=false;c.ReturnTail.X=17.5f;
 CHECK(c.ReturnDuration()==c.ReturnDuration(true)&&c.ReturnPosition(c.ReturnDuration()).X==17.5f);
 c.Last=true;c.Outbound=true;c.ReturnStart=-2.f;c.ReturnTail.X=28.f;c.ReturnHead={17.5f,-1.635f,0.f};
 CHECK(c.ReturnDuration()==c.ReturnDuration(true));
 FWayfarerGameplay g;
 auto& box=g.Cargo;
 box.Outbound=true;
 box.Received.push_back({{17.5f,0,0},5,{2}});box.FirstBatchReceipt=1;
 box.Received.push_back({{17.5f,0,0},0,{8}});
 for(int i=0;i<40;++i){g.TickCargo(.1f,true);CHECK(!g.Session.writes&&box.FeedingRack()==8);}
 g.TickCargo(.1f,true);CHECK(g.Session.posted==8&&g.Session.writes==1&&box.FeedingRack()==0);
 box.Received.push_back({{17.5f,0,0},4,{4}});g.Session.fail=true;
 g.TickCargo(.1f,true);CHECK(g.Session.writes==2&&g.Session.posted==8&&g.IntakeRetry>0);
 auto reopen=g;reopen.IntakeRetry=0;reopen.Session.fail=false;
 reopen.TickCargo(.02f,true);CHECK(reopen.Session.writes==3&&reopen.Session.posted==12);
 const int stopped=box.advances;
 for(int i=0;i<9;++i)g.TickCargo(.1f,true);
 CHECK(box.advances==stopped&&g.Session.posted==8);
 g.Session.fail=false;g.TickCargo(.1f,true);
 CHECK(g.Session.writes==3&&g.Session.posted==12&&box.advances==stopped+1);
 for(int i=0;i<10;++i)g.TickCargo(.1f,true);
 CHECK(g.Session.writes==3);
 Strike stop;stop.fire(.91f);float first=stop.pressure(.999937f,.096f),peak=0.f;
 for(int i=1;i<48000;++i)peak=FMath::Max(peak,stop.pressure(.999937f,.096f));
 CHECK(first<.000001f&&peak>.65f&&peak<.75f);
 auto* fp=fopen("scan.bin","wb");
 fprintf(fp,"{\"load_return_old_s\":%.6f,\"new_s\":%.6f,\"scale_min_mps\":%.6f,\"peak_mps\":%.6f,\"checkpoint_max_error_mm\":%.6f,\"blocks\":%d,\"intake_write_attempts_including_one_failure\":%d,\"brake_peak\":%.6f}",old,T,lo,hi,err*1000,blocks,g.Session.writes,peak);fclose(fp);
}
"""

if __name__=='__main__':
    v=sys.argv[1] if len(sys.argv)>1 else 'crossing173'
    data=json.loads(compile_dump(build(v),standalone=True))
    data['source']=v+'+intake_lane' if v=='crossing173' else v
    store(OUT/'ue59'/('intake-'+v+'.json'),data)
    print(data)
