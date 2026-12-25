"""Connect one physical pier row to this pilot's own clearances. No change to the traffic protocol."""
def install(change,read,unit):
    from . import harbour67
    harbour67.install(change,read,unit)
    # Install the pilot's pass independently of the three public occupancy
    # indicators. A different pilot can be in the same door.
    head='extern void WFPresentSisterAt66(AWayfarerWorld&,const TCHAR*,int32,float,bool);'
    enter='void AnimatePiers297(AWayfarerWorld& Station,float Seconds){'
    base=unit('pier_flow.inl')
    old=base[base.index(enter):].rstrip()
    first='    if(!Link->Piers297||!Type(Packet,"pierFlow",EJson::Array))return;'
    tick='    Link->FlowAt297=FPlatformTime::Seconds();'
    clear='    double FlowAt297=-30.;'
    change('GameRuntime.cpp',
        (head,head+"""
extern void WFPresentPier67(AWayfarerWorld&,int32,int32,bool,bool,float,bool,float);
extern void WFDarkenPiers67(AWayfarerWorld&);
extern void WFStowPiers67(AWayfarerWorld&);
extern int32 WFPierSignals67(AWayfarerWorld&);
extern int32 WFReadPier300(AWayfarerWorld&,int32);"""),
        (clear,clear+'\n    bool Clearing300=false;'),
        (first,'    Link->Clearing300=false;Link->FlowAt297=-30.;\n'+first),
        (tick,tick+'\n    const auto Out300=M(Packet,"havenExit");\n    Link->Clearing300=Out300&&S(Out300,"phase")==TEXT("clearing");'),
        (old,unit('pier_lamp.inl').rstrip()))
    # Read actual visible lenses for observer checks. No pilot or permit data.
    change('HangarSigns.cpp',('int32 WFPierSignals67(AWayfarerWorld& World){return WFBerth::count67(World);}',"""int32 WFPierSignals67(AWayfarerWorld& World){return WFBerth::count67(World);}
int32 WFReadPier300(AWayfarerWorld& World,int32 Door){
    if(Door<0||Door>=3)return -1;
    for(auto& Q:WFBerth::quays67())if(Q.Owner.Get()==&World&&Q.Anchor.IsValid()){
        const auto& H=Q.Door[Door];
        if(H.Out!=1||!H.Body.IsValid())return -1;
        const auto& S=H.State;
        if(!S.live())return 0;
        return S.Flow+(S.Own?4:0)+(S.invites()?8:0);
    }
    return -1;
}"""))
