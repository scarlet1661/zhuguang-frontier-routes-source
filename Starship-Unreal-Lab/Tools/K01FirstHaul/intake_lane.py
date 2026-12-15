"""Final loading run, real intake timing, and the field-drive pressure envelope."""

def install(read,write,unit,patch):
    f="WayfarerCargo.h"
    s=patch(read(f),"    float ReturnDuration() const;","""    bool CanRunThrough() const;
    float RunThroughStart() const;
    float MapReturnClock(float Clock,bool Save) const;
    float ReturnDuration(bool Legacy=false) const;""")
    s=patch(s,"FVector3f ReturnPosition(float Clock) const;","FVector3f ReturnPosition(float Clock,bool Legacy=false) const;")
    s=patch(s,"    int ScaleUnits(int k) const;","""    int ScaleUnits(int k) const;
    static constexpr float BeltSeat=.65f+3.42f;
    int FeedingRack() const;
    int StoredOnRack() const {return ReceivedThisBatch()-FeedingRack();}""")
    write(f,s)
    f="WayfarerCargo.cpp"
    s=patch(read(f),"float FWayfarerCargo::ReturnDuration() const {return ",unit("through_lane.inl")+"""
float FWayfarerCargo::ReturnDuration(bool Legacy) const {
    if(!Legacy && CanRunThrough())return WFQuay::ThroughLane{RunThroughStart(),ReturnTail.X}.End();
    return """)
    s=patch(s,"FVector3f FWayfarerCargo::ReturnPosition(float Clock) const {if(Clock<","""FVector3f FWayfarerCargo::ReturnPosition(float Clock,bool Legacy) const {
    if(!Legacy && CanRunThrough() && Clock>=RunThroughStart()){
        const WFQuay::ThroughLane Path{RunThroughStart(),ReturnTail.X};
        return FVector3f(Path.X(Clock),ReturnTail.Y,ReturnTail.Z);
    }
    if(Clock<""")
    s=patch(s,"double(LegIndex()==2?Elapsed:ReturnClock)","double(LegIndex()==2?Elapsed:MapReturnClock(ReturnClock,true))")
    s=patch(s,"Trial.Tick(AtTime,true,nullptr);","Trial.Tick(Trial.MapReturnClock(AtTime,false),true,nullptr);")
    # Keep the physical travel and stock threshold on the same parameters.
    s=patch(s,"Smooth((Part.BeltTime-.65f)/3.42f)","Smooth((Part.BeltTime-.65f)/(BeltSeat-.65f))")
    write(f,s)
    f="WayfarerGameplay.cpp"
    s=read(f)
    s=patch(s,'const int due=WFEconomy::DueFreight(Session.Data());','int due=WFEconomy::DueFreight(Session.Data());')
    k=s.index("    auto writeRack=")
    j=s.index("    if(WasBusy&&!Cargo.Busy()",k)
    block=s[k:j]
    assert block.count("Cargo.ReceivedThisBatch()")==5
    block=block.replace("Cargo.ReceivedThisBatch()","Cargo.StoredOnRack()")
    block=patch(block,'if(Session.PostFreight(Cargo.StoredOnRack())){',
                'if(Session.PostFreight(Cargo.StoredOnRack())){\n            due=WFEconomy::DueFreight(Session.Data());')
    block=patch(block,"""    const int before=Cargo.StoredOnRack();
    Cargo.Tick(FMath::Min(Delta,.1f),BoardingReady,&Feet);
    if(due&&Cargo.StoredOnRack()>before&&!writeRack())return;""","""    else if(due && !writeRack())return; // e.g. resumed at the failed warehouse write
    Cargo.Tick(FMath::Min(Delta,.1f),BoardingReady,&Feet);
    if(due && !writeRack())return;""")
    write(f,s[:k]+block+s[j:])
    screens(read,write,patch)
    f="WayfarerGameRuntime.cpp"
    s=patch(read(f),"    void fire(float strength){s=strength;t=0;}","""    void fire(float strength){s=strength;t=0;}
    float pressure(float rate,float rise){
        const float peak=tick(rate);
        const float p=FMath::Min(1.f,t/rise);
        return peak*p*p*(3.f-2.f*p);
    }""")
    s=patch(s,"Q=Rush.tick(.999918f), Brake=Decel.tick(.999937f);","Q=Rush.pressure(.999918f,.050f), Brake=Decel.pressure(.999937f,.096f);")
    write(f,s)

def screens(read,write,patch):
    f="WayfarerWorkbench298.inl"
    s=patch(read(f),"if(Unloading||WFEconomy::DueFreight(Live)>0){","if(Unloading||Car.FeedingRack()||WFEconomy::DueFreight(Live)>0){")
    s=patch(s,'return C.UsesCustomRig()?TEXT("搬运车归位中"):TEXT("空车返回库内");','''if(C.UsesCustomRig())return TEXT("搬运车归位中");
        if(C.TransferOutbound() && FMath::Abs(C.ReceiveYaw)>.5f)return TEXT("货叉回正");
        if(!C.TransferOutbound() && C.RoverPosition.X<6.4f)return TEXT("空车出舱");
        if(!C.TransferOutbound() && C.LiftHeight> -1.63f)return TEXT("货梯下降");
        const float d=(C.TransferOutbound()?28.f:27.5f)-C.RoverPosition.X;
        return d<.6f?FString(TEXT("停车对位")):
            FString::Printf(TEXT("距车位 %d m"),int32(FMath::CeilToInt(d)));''')
    s=patch(s,'if(LiveCart.FinalReturn()&&(LiveCart.UsesCustomRig()||LiveCart.Retract<=.01f))return FString();',
               'if(LiveCart.FinalReturn()&&LiveCart.UsesCustomRig())return FString();')
    s=patch(s,'for(int j=0;j<(ShowRack?3:2);++j){','for(int j=0;j<(Runtime->Game->Cargo.TransferOutbound()?4:ShowRack?3:2);++j){')
    s=patch(s,'outgoing?TEXT("入库"):TEXT("在船");','outgoing?(j==2?TEXT("输送中"):TEXT("已入库")):TEXT("在船");')
    s=patch(s,'M.TransferOutbound()?M.ReceivedThisBatch():PhysicallyOnBoard(M);',
              'M.TransferOutbound()?(j==2?M.FeedingRack():M.StoredOnRack()):PhysicallyOnBoard(M);')
    s=patch(s,'bool inMotion=(j==1&&OnTruck(M)>0);',
              'bool inMotion=(j==1&&OnTruck(M)>0)||(j==2&&M.TransferOutbound()&&M.FeedingRack()>0);')
    s=patch(s,'M.PendingUnits()>OnTruck(M):j==1?OnTruck(M)>0:true;',
              'M.PendingUnits()>OnTruck(M):j==1?OnTruck(M)>0:j==2&&M.TransferOutbound()?M.FeedingRack()>0:true;')
    s=patch(s,'Place(Buying?TEXT("已装船"):TEXT("已入库"),Qty-Waiting);','''const int Belt=Buying?0:FMath::Min(Qty-Waiting,Truck.FeedingRack());
            Place(TEXT("输送中"),Belt);
            Place(Buying?TEXT("已装船"):TEXT("已入库"),Qty-Waiting-Belt);''')
    write(f,s)
    f="WayfarerInterface225.cpp"
    s=patch(read(f),'else if(G.Cargo.FinalReturn())R.Next=TEXT("等搬运车归位");','''else if(G.Cargo.FeedingRack()>0)R.Next=FString::Printf(TEXT("输送中 %d U · 已入库 %d U"),G.Cargo.FeedingRack(),G.Cargo.StoredOnRack());
        else if(G.Cargo.FinalReturn())R.Next=TEXT("等搬运车归位");''')
    write(f,s)
