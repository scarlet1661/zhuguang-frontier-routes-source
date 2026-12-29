"""T0017. Player kiosk eligibility & thresholds. Pure maths/service functions from UE,
fixture transforms. Occlusion is checked separately in Unreal. The separate client walk checks actual collision."""
from pathlib import Path
import hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from orbit_verify import compile_dump

def verify(sel):
    def raw(name):
        return (sel/('Wayfarer'+name+'.cpp')).read_text('utf-8-sig')
    def func(name,text):
        a=text.index('bool AWayfarerWorld::'+name+'(')
        return text[a:text.index('\n}',a)+2]
    interior=raw('StationInterior')
    points='\n'.join([func('StationServicePoint',interior),func('StationServiceReach',interior),
                       func('SurfaceServicePoint',raw('SurfacePort'))])
    s=raw('Interaction')
    range_mask=s[s.index('        const FVector Delta=Point-Eye;'):s.index('        FHitResult Hit;',s.index('        const FVector Delta=Point-Eye;'))]
    busy=next(v for v in s.splitlines() if 'if(Id==TEXT("surface_service")&&Game->Cargo.Busy())return;' in v)
    assert 'Point-Direction*2,ECC_Visibility,Query))return;' in s
    # Test queried dock/context/geometry, not an imitation of the production predicate.
    src=r'''#include <string>
#include <map>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#define TEXT(a) a
struct FString:std::string{
 using std::string::string;
 bool IsEmpty()const{return empty();}
};
struct FVector{
 double x=0,y=0,z=0;
 FVector operator-(const FVector& a)const{return {x-a.x,y-a.y,z-a.z};}
 FVector operator+(const FVector& a)const{return {x+a.x,y+a.y,z+a.z};}
 FVector operator*(double d)const{return {x*d,y*d,z*d};}
 FVector operator/(double d)const{return {x/d,y/d,z/d};}
 FVector operator-()const{return {-x,-y,-z};}
 static double DotProduct(FVector a,FVector b){return a.x*b.x+a.y*b.y+a.z*b.z;}
 double Size()const{return sqrt(DotProduct(*this,*this));}
 bool IsNearlyZero()const{return Size()<1.e-9;}
 static double Distance(FVector a,FVector b){return (a-b).Size();}
 FVector GetSafeNormal()const{return IsNearlyZero()?FVector{}:*this/Size();}
};
struct Root{
 FVector pos;
 Root* Get(){return this;}
 Root& GetComponentTransform(){return *this;}
 FVector TransformPosition(FVector a)const{return a+pos;}
 FVector TransformVectorNoScale(FVector a)const{return a;}
};
struct Roots{
 std::map<FString,Root> entries;
 Root* Find(const FString& k)const{
  auto v=entries.find(k);return v==entries.end()?nullptr:const_cast<Root*>(&v->second);
 }
};
struct AWayfarerWorld{
 FString ActiveContext,DockedPort;
 bool ContextsEnabled=true;
 Roots SurfaceRoots,Void;
 Root *IndustrialInteriorRoot=nullptr,*StationInteriorRoot=nullptr;
 Root* Resolve(const std::string& k)const{return Void.Find(k.c_str());}
 bool SurfaceServicePoint(const FString&,FVector&,FVector&)const;
 bool StationServicePoint(const FString&,FVector&,FVector&)const;
 bool StationServiceReach(const FString&,const FVector&)const;
};
''' +points+r'''
struct Cart{bool active;bool Busy()const {return active;}};
struct GameData{Cart Cargo;};
bool sign(FString Id,FVector Point,FVector Normal,FVector Eye,FVector Forward,bool cargo){
 GameData d{{cargo}};auto Game=&d;
 bool can=false;
 const double BestAlignment=cos(15.*acos(-1.)/180.);
 auto Consider=[&](){
''' +busy+'\n'+range_mask+r'''
   can=true;
 };
 Consider();return can;
}
int main(){
 AWayfarerWorld w;
 int checks=0,open=0,closed=0;
 auto ok=[&](bool b){++checks;if(!b){fprintf(stderr,"T0017 kiosk assertion %d\n",checks);exit(3);}};
 Root station{{-100,200,30}},exchange{{300,-320,40}};
 w.StationInteriorRoot=&station;w.IndustrialInteriorRoot=&exchange;
 w.Void.entries["world/belt_mine"].pos={55,10,70};
 w.Void.entries["world/silent_relay"].pos={-90,25,-20};
 w.SurfaceRoots.entries["agri_surface"].pos={30,50,-10};
 w.SurfaceRoots.entries["mine_surface"].pos={4200,40,-70};
 for(const FString& port:{"haven","relay","meadow","outer_hub","industrial_exchange","belt_mine","silent_relay","agri_surface","mine_surface","","unavailable"}){
  w.ActiveContext=w.DockedPort=port;
  for(const FString& id:{"surface_service","station_trade","station_supply","closed_gate"}){
   bool pad=port=="belt_mine"||port=="silent_relay"||port=="agri_surface"||port=="mine_surface";
   bool yes=(pad&&id=="surface_service")||((port=="outer_hub"||port=="industrial_exchange")&&id=="station_trade")||(port=="outer_hub"&&id=="station_supply");
   FVector p,n;
   ok(w.StationServicePoint(id,p,n)==yes);
   if(!yes){++closed;ok(!w.StationServiceReach(id,p));continue;}
   ++open;
   ok(!n.IsNearlyZero());
   FVector eye=p+n*142;
   ok(w.StationServiceReach(id,p+n*220));
   ok(!w.StationServiceReach(id,p+n*220.05));
   ok(!w.StationServiceReach(id,p-n*120));
   ok(sign(id,p,n,eye,-n,false));
   ok(sign(id,p,n,eye,-n,true)==!pad);
   ok(!sign(id,p,n,p+n,-n,false));
   ok(!sign(id,p,n,p+n*221,-n,false));
   ok(!sign(id,p,n,p-n*140,n,false));
   for(double yaw:{-16.,-14.,14.,16.}){
    double t=yaw*.017453292519943295;
    ok(sign(id,p,n,eye,(-n)*cos(t)+FVector(0,0,sin(t)),false)==(fabs(yaw)<15));
   }
   w.ActiveContext="other";
   ok(!w.StationServicePoint(id,p,n)&&!w.StationServiceReach(id,eye));
   w.ActiveContext=port;
   ok(w.StationServiceReach(id,eye));
  }
 }
 w.ActiveContext=w.DockedPort="belt_mine";w.Void.entries.clear();
 FVector p,n;
 ok(!w.StationServicePoint("surface_service",p,n));
 ok(!w.SurfaceServicePoint("silent_relay",p,n));
 ok(open==7&&closed==37);
 FILE* f=nullptr;
 if(fopen_s(&f,"scan.bin","wb"))return 5;
 fprintf(f,"%d %d %d",checks,open,closed);
 return fclose(f);
}'''
    chk,op,cl=map(int,compile_dump(src,standalone=True).split())
    return dict(assertions=chk,open=op,closed=cl,source=hashlib.sha256(src.encode()).hexdigest(),
                scope='native dock, reach and angle; simulated roots; no engine, triangle casts or human players')

if __name__=='__main__':print(json.dumps(verify(Path(sys.argv[1]))))
