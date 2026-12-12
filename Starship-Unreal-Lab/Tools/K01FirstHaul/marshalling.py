"""Collect prepared contract loads from the middle row while the first row receives returns."""
def apply(read,write,patch):
    f='WayfarerCargo.h'
    s=patch(read(f),'    bool FinalReturn() const', '''    bool LoadingHere() const;
    float PrepSeconds() const {return LoadingHere()?3.70f:0.f;}
    const FWayfarerBay* PackedTray(int Slot) const;
    bool FinalReturn() const''')
    # Separate hulls can have different tie-down arrangements.
    s=patch(s,'int32 Index,bool Upper);','int32 Index,bool Upper,bool SpreadFour=false);')
    write(f,s)
    f='WayfarerCargo.cpp'
    s=patch(read(f),'bool FWayfarerCargo::HasReceivingDock() const {','''bool FWayfarerCargo::LoadingHere() const {
    return !CustomRig && !Outbound && OnContractMove && State && Busy() && Jobs[0].Slot<2 &&
        In(S(State,"order_key"),{"relief","greenhouse","meadow_return"}) &&
        In(S(M(State,"flight"),"dock"),{"haven","meadow","relay"});
}
const FWayfarerBay* FWayfarerCargo::PackedTray(int Slot) const {
    if(!LoadingHere())return nullptr;
    for(int i=(Returning||CarrierVisible)?1:0;i<Jobs.Num();++i)
        if(!Jobs[i].Outbound&&Jobs[i].Slot==Slot)return &Jobs[i].Load;
    return nullptr;
}
bool FWayfarerCargo::HasReceivingDock() const {''')
    s=patch(s,'return !CustomRig && Outbound && State && !Jobs.IsEmpty() &&','return !CustomRig && (Outbound||LoadingHere()) && State && !Jobs.IsEmpty() &&')
    s=patch(s,'const float Row=25.5f+2.f*(Slot/2);','const float Row=LoadingHere()?27.5f:25.5f+2.f*(Slot/2);')
    s=patch(s,'CarrierPosition=At(Outbound?TripEnd():0);','CarrierPosition=At(Outbound?TripEnd():-PrepSeconds());')
    s=patch(s,'ParkPosition() const{return CustomRig','ParkPosition() const{if(LoadingHere())return FVector3f(27.5f,-1.635f,0);return CustomRig')
    s=patch(s,'ReturnEnd=Approach?8.5f:Outbound?.7f:0;','ReturnEnd=Approach?8.5f:Outbound||LoadingHere()?.7f:0;')
    s=patch(s,'Homes[Jobs[0].Slot].Z):FVector3f(28,-1.635f,0);','Homes[Jobs[0].Slot].Z):ParkPosition();')
    s=patch(s,'CarrierVisible=!Outbound;Revision++;','CarrierVisible=!Outbound&&!LoadingHere();Revision++;')
    s=patch(s,'if(Returning&&HasReceivingDock())','if(Returning&&Outbound&&HasReceivingDock())')
    # A second delivery is dispatched from the aisle where the cart just
    # set down its first pallet. Do not send it past that aisle and back.
    s=s.replace('T<4.9f&&!Approaching&&HasReceivingDock()', 'T<4.9f&&HasReceivingDock()')
    s=patch(s,'const float Row=LoadingHere()?', 'const float Row=Approaching?ReturnHead.X:LoadingHere()?')
    s=patch(s,'auto& Job=Jobs[0];Outbound=Job.Outbound;', '''const bool Reuse=Returning && HasReceivingDock() && Outbound && OnContractMove && Jobs[0].Outbound;
    auto& Job=Jobs[0];Outbound=Job.Outbound;''')
    # The four small cases of a half-load can occupy the four pads equally.
    # Calculate this once, so fork, restraints, carry and receipt share the pose.
    s=patch(s,'ProfileFor(Cells,Index,Index==2||Index==4);','ProfileFor(Cells,Index,Index==2||Index==4,true);')
    s=patch(s,'FWayfarerCargo::ProfileFor(const TArray<Map>& Cells,int32 Index,bool Upper)', 'FWayfarerCargo::ProfileFor(const TArray<Map>& Cells,int32 Index,bool Upper,bool SpreadFour)')
    s=patch(s,'ProfileFor(Bins[J],J,Ship.Bays[J].Upper)', 'ProfileFor(Bins[J],J,Ship.Bays[J].Upper,Ship.Id==WFVessel::Kestrel().Id)')
    s=patch(s,'ProfileFor(Changed,J,New[J].Upper)', 'ProfileFor(Changed,J,New[J].Upper,!CustomRig)')
    s=patch(s,'int32 N=Large?4:1,Col=J%2,Level=Bay.Upper?0:(J/2)%2,Row=Bay.Upper?J/2:J/4;', '''const bool SingleLayer=Bay.Upper||(SpreadFour&&!Large&&Packed.Num()==4);
        int32 N=Large?4:1,Col=J%2,Level=SingleLayer?0:(J/2)%2,Row=SingleLayer?J/2:J/4;''')
    s=patch(s,'RoverPosition=ParkPosition();BoardingOpen=true;','if(!Reuse)RoverPosition=ParkPosition();BoardingOpen=true;')
    s=patch(s,'Returning=false;if(Busy())StartJob();else{RoverVisible=false;', 'if(Busy())StartJob();else{Returning=false;RoverVisible=false;')
    s=patch(s,'Homes[Jobs[0].Slot].Z):ParkPosition();','''Homes[Jobs[0].Slot].Z):
        Outbound && OnContractMove && HasReceivingDock() && Jobs.Num()>1 && Jobs[1].Outbound ? Base(ReturnEnd) : ParkPosition();''')
    # Only the laden end calls for the fork to withdraw. At a pickup the
    # empty truck can move immediately, with the acceleration of the aisle.
    s=patch(s,'float FWayfarerCargo::ReturnDuration() const {return .55f+', '''float FWayfarerCargo::ReturnDuration() const {return (Approaching&&HasReceivingDock()?0.f:.55f)+''')
    s=s.replace('Clock-.55f-HeadDuration()', 'Clock-(Approaching&&HasReceivingDock()?0.f:.55f)-HeadDuration()')
    s=patch(s,'if(Clock<.55f+HeadDuration())', 'if(Clock<(Approaching&&HasReceivingDock()?0.f:.55f)+HeadDuration())')
    s=patch(s,'FMath::Max(0.f,Clock-.55f)*2.5f', 'FMath::Max(0.f,Clock-(Approaching&&HasReceivingDock()?0.f:.55f))*2.5f')
    s=patch(s,'float Timeline=Outbound?TripEnd()-Elapsed:Elapsed,','float Timeline=Outbound?TripEnd()-Elapsed:Elapsed-PrepSeconds(),')
    s=patch(s,'const float A=RackAngle(NextTime);','''const float A=RackAngle(NextTime)*(LoadingHere()?Smooth((NextTime+3.70f)/.98f):1.f);''')
    s=patch(s,'CarrierPosition=NextAt;RoverPose(BaseAt,NextAt,true);','''CarrierPosition=NextAt;
    if(LoadingHere()&&NextTime<-2.f){
        // Swivel with a lowered empty fork. Only after arriving square to
        // the rack, raise the tine carriage and extend into the two slots.
        const float Grip=Smooth((NextTime+2.74f)/.74f);
        RoverPose(BaseAt,NextTime< -2.72f?BaseAt:NextAt,false,Grip);
        CarrierVisible=false;
    }else{
        if(LoadingHere()&&!CarrierVisible){CarrierVisible=true;Revision++;}
        RoverPose(BaseAt,NextAt,true);
    }''')
    s=patch(s,'Elapsed>=(Outbound?TripEnd()-ReceiptTime():TripEnd())','Elapsed>=(Outbound?TripEnd()-ReceiptTime():TripEnd()+PrepSeconds())')
    s=patch(s,'Trial.TripEnd()-(Off?Trial.ReceiptTime():0.f);','Trial.TripEnd()-(Off?Trial.ReceiptTime():-Trial.PrepSeconds());')
    write(f,s)
    f='WayfarerCargoPresentation.h'
    write(f,patch(read(f),'    FString CarrierKey;','''    FString CarrierKey;
    UPROPERTY() TArray<TObjectPtr<USceneComponent>> Staging;
    FString PreparedKey[2];'''))
    f='WayfarerCargoPresentation.cpp'
    s=patch(read(f),'    if(Model.HasCarrier()){auto K=Key','''    // Stock on the dispatch shelf exists before the next cart comes
    // around. Transfer ownership of the visual at exactly the grip edge.
    if(Ship||Staging.Num()){
        if(Staging.IsEmpty())Staging.SetNum(2);
        for(int k=0;k<2;++k){
            const auto* Tray=Ship?Model.PackedTray(k):nullptr;
            if(Tray){
                const auto Id=Key(*Tray,true);
                if(!Staging[k]||PreparedKey[k]!=Id){
                    Erase(Staging[k]);PreparedKey[k]=Id;
                    auto* Holder=Visual(*Tray,true);Staging[k]=Holder;
                    Holder->SetRelativeLocationAndRotation(FVector(k?-185.:185.,2750.,-131.5),FRotator(0.,k?90.:-90.,0.));
                }
            }else if(Staging[k]){
                Erase(Staging[k]);Staging[k]=nullptr;PreparedKey[k].Empty();
            }
        }
    }
    if(Model.HasCarrier()){auto K=Key''')
    write(f,s)
