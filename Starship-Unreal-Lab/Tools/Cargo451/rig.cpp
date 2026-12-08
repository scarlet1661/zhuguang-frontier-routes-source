namespace
{
FVector3f CargoMetres(FVector3f P){return FVector3f(P.Y,P.Z,P.X)/100.f;}
bool FiniteCargo(FVector3f P){return FMath::IsFinite(P.X)&&FMath::IsFinite(P.Y)&&FMath::IsFinite(P.Z);}
bool TrackValid(const FWayfarerCargoTrack& Track)
{
    if(Track.Keys.Num()<3||Track.Keys[0].Time>=0||Track.Keys.Last().Time<=0)return false;
    bool Zero=false;float Last=-TNumericLimits<float>::Max();
    for(const auto& K:Track.Keys){
        if(!FMath::IsFinite(K.Time)||K.Time<=Last||!FiniteCargo(K.CaseCm)||!FiniteCargo(K.RoverCm)
            ||!FMath::IsFinite(K.LiftCm)||!FMath::IsFinite(K.GateCm)||K.GateCm<0||!FMath::IsFinite(K.Door)||K.Door<0||K.Door>1)return false;
        Last=K.Time;Zero|=K.Time==0;
    }
    return Zero;
}
}
FWayfarerCargo::FWayfarerCargo(){Homes.Init(FVector3f::ZeroVector,5);BayVisible.Init(false,5);}
int FWayfarerCargo::SlotCapacity(int Slot) const
{
    return CustomRig?(Vessel.Bays.IsValidIndex(Slot)?Vessel.Bays[Slot].Units:0):(Slot>=0&&Slot<5?BayCapacity[Slot]:0);
}
bool FWayfarerCargo::ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const Map& D)
{
    if(Busy()||!Received.IsEmpty()||Routes.Num()!=Definition.Bays.Num())return false;
    TArray<FWayfarerBay> Planned;if(!TryPlan(D,Definition,Capacity,Planned))return false;
    FVector3f Park;bool First=true;
    for(const auto& Track:Routes){
        if(!TrackValid(Track))return false;
        for(const auto& K:Track.Keys)if(K.Time==0){if(!First&&!K.RoverCm.Equals(Park,.001f))return false;Park=K.RoverCm;First=false;}
    }
    // All validation precedes mutation, including the existing cargo payload.
    Vessel=Definition;VesselCapacity=Capacity;Tracks=Routes;CustomRig=true;
    Homes.SetNum(Routes.Num());BayVisible.Init(false,Routes.Num());
    for(int J=0;J<Routes.Num();++J)Homes[J]=CargoMetres(Routes[J].Keys.Last().CaseCm);
    RoverPosition=CargoMetres(Park);ToolTarget=RoverPosition;CarrierPosition=RoverPosition;
    HasRoverPose=false;Loaded=Waiting=CarrierVisible=RoverVisible=BoardingOpen=false;
    Returning=Approaching=Gripping=OriginPending=false;Travel=WheelHeading=0;Retract=1;
    State=Clone(D);Visible=MoveTemp(Planned);for(int J=0;J<Visible.Num();++J)SetBay(J,Visible[J]);
    LiftHeight=Tracks[0].Keys[0].LiftCm/100;GateHeight=EntryOpening=0;Revision++;return true;
}
bool FWayfarerCargo::PlanCurrent(const Map& D,TArray<FWayfarerBay>& Out) const
{
    if(CustomRig)return TryPlan(D,Vessel,VesselCapacity,Out);
    Out=Plan(D);return Out.Num()==5;
}
FWayfarerCargoKey FWayfarerCargo::Sample(float Time) const
{
    const auto& Keys=Tracks[Jobs[0].Slot].Keys;
    if(Time<=Keys[0].Time)return Keys[0];if(Time>=Keys.Last().Time)return Keys.Last();
    for(int J=1;J<Keys.Num();++J)if(Time<=Keys[J].Time){
        const auto& A=Keys[J-1];const auto& B=Keys[J];float F=(Time-A.Time)/(B.Time-A.Time);
        FWayfarerCargoKey K;K.Time=Time;K.CaseCm=FMath::Lerp(A.CaseCm,B.CaseCm,F);K.RoverCm=FMath::Lerp(A.RoverCm,B.RoverCm,F);
        K.LiftCm=FMath::Lerp(A.LiftCm,B.LiftCm,F);K.GateCm=FMath::Lerp(A.GateCm,B.GateCm,F);K.Door=FMath::Lerp(A.Door,B.Door,F);return K;
    }
    return Keys.Last();
}
float FWayfarerCargo::TripEnd() const{return CustomRig?Tracks[Jobs[0].Slot].Keys.Last().Time:10.9f;}
float FWayfarerCargo::ReceiptTime() const{return CustomRig?Tracks[Jobs[0].Slot].Keys[0].Time:-2.f;}
FVector3f FWayfarerCargo::ParkPosition() const{return CustomRig?CargoMetres(Sample(0).RoverCm):FVector3f(28,-1.635f,0);}
