"""Crossing diagnostic sibling only. CPU sections plus time until the next simulation tick.
No new files, hooks or polling on the frame path. Data leaves only on an explicit reading.
"""
HEADER = '''namespace WFEntry294 {
struct FSlice { double Start,Last,Ms[12]; };
static FSlice Recent[1024];
static uint32 Index;
static void Begin(){
    const double T=FPlatformTime::Seconds();
    if(Index){auto& Last=Recent[Index%1024];Last.Ms[11]=1000.*(T-Last.Last);}
    auto& X=Recent[++Index%1024];X={};X.Start=X.Last=T;
}
static void At(int32 I){
    if(!Index)return;
    auto& X=Recent[Index%1024];
    const double T=FPlatformTime::Seconds();
    X.Ms[I]+=1000.*(T-X.Last);X.Last=T;
}
WFData::Map Report(){
    const double Now=FPlatformTime::Seconds(); WFData::List Rows;
    int32 N=0; double Sums[12]={};
    for(uint32 Back=1;Back<FMath::Min<uint32>(Index,1024u);++Back){
        const auto& X=Recent[(Index-Back)%1024];
        if(Now-X.Start>17.)break;
        ++N;
        const double Total=(Recent[(Index-Back+1)%1024].Start-X.Start)*1000.;
        for(int32 K=0;K<12;++K)Sums[K]+=X.Ms[K];
        if(Total<48.&&Rows.Num()>=1)continue;
        if(Rows.Num()>=80&&Total<88.)continue;
        WFData::List Cell=WFData::Array({X.Start,Total});
        for(double V:X.Ms)Cell.Add(MakeShared<FJsonValueNumber>(double(FMath::RoundToInt(100.*V))*.01));
        Rows.Add(MakeShared<FJsonValueArray>(Cell));
        if(Rows.Num()>=124)break;
    }
    WFData::List Summary;
    for(double X:Sums)Summary.Add(MakeShared<FJsonValueNumber>(X/FMath::Max(1,N)));
    return WFData::Make({{"frames",N},{"means",Summary},{"long",Rows},{"now",Now}});
}
}
'''
LABELS=('network','space','course','freight','ship','pose','wharf','scenery','exterior','audio','cab','outside')
def observer(sound,hud,patch):
    top='namespace WFLaneReview {extern bool UseNormalFlightTick;}'
    sound=patch(sound,top,HEADER+top)
    lead='    Super::Tick(Delta);WFLane::Tick(*this,Delta);'
    sound=patch(sound,lead,'    WFEntry294::Begin();\n'+lead)
    dock="Dock421" if "const FString Dock421=Visiting421?" in sound else "Game->Flight.State.Dock"
    for i,(anchor,before) in enumerate([
       ('WFLane::Tick(*this,Delta);',False),
       ('    if(NavigationReady)FixedClock+=Delta;',True),
       ('    if(VesselBinding)VesselBinding->UpdateBerthReference();',True),
       ('Game->Feet=WorldFeet;Cargo->SetSessionState(Game->Session.Data());Cargo->Apply();',False),
       ('else Ship->Advance(Delta,&Feet,Engineer?&CrewFeet:nullptr);',False),
       (f'Stations->Advance(Delta,{dock},&Feet,Cargo->Model.Busy()||Cargo->Model.ShowingStop());',True),
       ('Stations->IndicateLoad(Game->Flight.State.Dock,Cargo->Model.ScaleUnits(0),Cargo->Model.ScaleUnits(1));',True),
       ('WFLane::MillVisit285(*Stations);',False),
       ('Simulate(Delta,Manual,Input.Y,Input.X,RollKey);',False),
       ('WFInteriorSound::Tick(*this,Delta);',False),
       ('if(Cabin)Cabin->Apply(*Game,FMath::Min(Delta,.1f),VesselBoardingExtension());RefreshInput();',False)]):
        stamp=f'WFEntry294::At({i});'
        sound=patch(sound,anchor,stamp+anchor if before else anchor+stamp)
    hook='    if(Op==TEXT("state")&&Arg==TEXT("quay")) Packet->SetObjectField(TEXT("visiting"),WFLane::VisibleTraffic290());'
    extra='''    if(Op==TEXT("state")&&Arg==TEXT("entry294"))Packet->SetObjectField(TEXT("slices"),WFEntry294::Report());'''
    hud=patch(hud,hook,hook+'\n'+extra)
    include='#include "WayfarerGameRuntime.h"'
    hud=patch(hud,include,include+'\nnamespace WFEntry294 {TSharedPtr<FJsonObject> Report();}')
    return sound,hud
