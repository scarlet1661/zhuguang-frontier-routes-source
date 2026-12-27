// Dry run of the station autopilot. No session callbacks, RNG, world or save.
#include "WayfarerQuantumNavigation.h"
#include "WayfarerSmoothFlight.h"

namespace ZGChill355 {
using namespace WFData;
struct FClock {
    double Launch=0, Cruise=0, Final=0;
    int Seconds() const {return Cruise>0 ? int(FMath::CeilToInt(Launch+Cruise+Final)) : 0;}
};
inline FClock Schedule(const FString& Origin,const FString& To,float SpeedLimit,bool Rapid){
    FClock timing;
    if(Origin.IsEmpty()||To.IsEmpty()||To==Origin||SpeedLimit<=0||!Rapid||
       WFCatalog::IsSurface(Origin)||WFCatalog::IsSurface(To))return {};
    auto pilot=[&](FWayfarerFlight& plane){
        plane.CanTravel=true;
        plane.Persist=[](const FWayfarerFlightSnapshot&,bool){return true;};
        plane.PropulsionLimit=SpeedLimit;
        plane.OriginPort=Origin;plane.Destination=To;
        plane.ExpressPilot=In(Origin,{"haven","relay","meadow"})&&In(To,{"haven","relay","meadow"});
    };
    FWayfarerFlight out;
    pilot(out);
    out.State.Dock=out.State.SceneContext=Origin;
    out.State.Position=FWayfarerFlight::Port(Origin);
    if(!out.StartJourney(true,false))return {};
    constexpr float dt=.05f;
    FVector3d entry=FVector3d::ZeroVector;
    for(int step=1;step<=800;++step){
        out.Tick(dt,true);
        entry=FVector3d(out.State.Position-FWayfarerFlight::Port(Origin));
        if(WFQuantumNavigation::AdmitEntry(Origin,entry)){
            timing.Launch=step/20.;break;
        }
    }
    if(timing.Launch<=0)return {};
    const bool seamless=out.ExpressPilot&&FMath::Abs(out.Speed-120./4.5)<.01;
    auto plan=WFQuantumNavigation::Plan(Origin,To,entry,false,
        seamless&&WFQuantumNavigation::OuterGateAvailable(Origin,To,entry));
    if(!plan.Valid)return {};
    timing.Cruise=WFSmoothFlight::RemainingSeconds(plan,WFTransit::FState{},SpeedLimit);
    FWayfarerFlight dock;
    pilot(dock);
    dock.State.Dock.Empty();dock.State.SceneContext=To;
    dock.State.Position=FWayfarerFlight::Port(To)+FVector3f(plan.Exit);
    dock.State.Yaw=seamless?UE_PI:0.f;
    dock.Speed=seamless?FMath::Min(32.f,SpeedLimit):0.f;
    if(!dock.StartJourney(true,false))return {};
    for(int step=1;step<=1800;++step){
        dock.Tick(dt,true);
        if(dock.State.Dock==To){timing.Final=step/20.;return timing;}
    }
    return {};
}

struct FPrice {
    int Space=0, Safe=0, Best=0, Worst=0;
    double Low=0,High=0,Rate=0;
    bool Fits=false, CanSell=false;
};
struct FLot {
    Map Ahead;
    FString To;
    int Qty=0,Other=0,Space=0,Grade=0;
    double Initial=0,Temperature=4;
    bool Broken=false, Bypass=false, Protected=false, Legacy=false;
    int Chance=0;
};
inline FLot Inspect(const Map& data,const FString& to,int units,double quality,bool next){
    auto economy=M(data,"economy"),v=M(data,"voyage");
    FLot lot;lot.To=to;
    lot.Qty=units;
    lot.Initial=FMath::Clamp(quality,0.,100.);
    lot.Other=WFEconomy::Units(economy)+WFEconomy::Reserved(data)-I(M(M(economy,"hold"),"medicine"),"units");
    lot.Space=BaseSpace(economy);
    lot.Grade=WFEconomy::Level(economy,TEXT("insulation"));
    lot.Broken=WFCold::Broken(data);lot.Bypass=WFCold::Bypassed(data);
    lot.Legacy=B(v,"legacy");
    lot.Protected=WFFleet::Model(economy)==TEXT("snowowl_c03");
    lot.Temperature=next&&!lot.Broken?4.:FMath::Clamp(N(v,"temperature"),2.,22.);
    auto risk=WFCold::Forecast(data,next);
    lot.Chance=lot.Legacy||lot.Protected||lot.Bypass?0:lot.Broken?100:B(risk,"known")?I(risk,"chance"):100;
    if(!to.IsEmpty()&&WFEconomy::CanTrade(economy,to,TEXT("medicine"),false))
        lot.Ahead=WFEconomy::ProjectedMarket(economy,to);
    return lot;
}
// Quote the entire medicine lot at the same receiving shift for every rig.
// The low end is the earliest possible unassisted failure (14s on fresh starts).
// One extra tick covers crossing the alarm within the tick, no dice are drawn.
inline FPrice Estimate(const FLot& lot,int seconds,bool cold,bool thermo){
    FPrice p;
    p.Space=lot.Space-(cold?4:thermo?-ZGBus::Modules[ZGBus::Thermo].Space:0);
    p.Fits=lot.Qty>0&&lot.Other+lot.Qty<=p.Space;
    p.Rate=ConfigurationRate(lot.Grade,cold,thermo);
    p.Safe=FMath::Max(0,int((8.-lot.Temperature)/p.Rate+1.e-7));
    p.High=p.Low=lot.Initial;
    // Same temperature cap, threshold, right-endpoint sampling and quality clamp as Advance.
    double t=lot.Temperature;
    if(seconds>0&&!lot.Legacy&&(lot.Chance>0||t>8.)){
        const double lag=lot.Broken?0.:13.9;
        const double end=FMath::Min(3600.,double(seconds));
        for(int i=0;i<10*end&&p.Low>0.;++i){
            const bool failed=lot.Chance>0&&i>=int(lag*10+.01);
            const double dest=failed?22.:lot.Protected&&lot.Broken?6.:lot.Bypass?8.:4.;
            const double rate=failed?p.Rate:lot.Protected&&lot.Broken?.6:lot.Bypass?.25:.4;
            t+=FMath::Clamp(dest-t,-.1*rate,.1*rate);
            p.Low=FMath::Max(0.,p.Low-FMath::Max(0.,t-8.)*.008);
        }
    }
    if(p.Fits&&lot.Ahead&&seconds>0&&WFEconomy::DistrictRoom(lot.Ahead,lot.To,TEXT("medicine"))>=lot.Qty){
        p.CanSell=true;
        p.Best=WFEconomy::TradeTotal(lot.Ahead,lot.To,TEXT("medicine"),lot.Qty,false,p.High);
        p.Worst=WFEconomy::TradeTotal(lot.Ahead,lot.To,TEXT("medicine"),lot.Qty,false,p.Low);
    }
    return p;
}
} // ZGChill355