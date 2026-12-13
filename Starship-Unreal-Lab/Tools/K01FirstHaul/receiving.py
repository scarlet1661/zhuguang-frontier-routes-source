"""Make the cart turn in the painted aisle and present a supported tray on the existing fork axis."""
def install(read,write,unit,patch):
    f='WayfarerCargo.h'
    s=patch(read(f),'float WheelHeading=0;', '''float WheelHeading=0;
    float ReceiveYaw=0;   // rotation of the whole rover about the local vertical, in degrees
    float PivotRoll=0;''')
    s=patch(s,'    float ReceiptTime() const;', '''    float ReceiptTime() const;
    bool HasReceivingDock() const;
    FVector3f RackPosition(float T,bool Body) const;
    float RackAngle(float T) const;''')
    write(f,s)
    f='WayfarerCargo.cpp'
    s=patch(read(f),'float FWayfarerCargo::HeadDuration()',unit('rack_path.inl')+'\nfloat FWayfarerCargo::HeadDuration()')
    s=patch(s,'Outbound=Job.Outbound;StoppedByCrew=false;', 'Outbound=Job.Outbound;StoppedByCrew=false;ReceiveYaw=0;PivotRoll=0;')
    s=patch(s,'if(CustomRig)return CargoMetres(Sample(T).CaseCm);','''if(CustomRig)return CargoMetres(Sample(T).CaseCm);
    if(T<4.9f&&!Approaching&&HasReceivingDock())return RackPosition(T,false);''')
    s=patch(s,'if(CustomRig)return CargoMetres(Sample(T).RoverCm);auto P=At(T);','''if(CustomRig)return CargoMetres(Sample(T).RoverCm);
    if(T<4.9f&&!Approaching&&HasReceivingDock())return RackPosition(T,true);
    auto P=At(T);''')
    s=patch(s,'Elapsed+=Dt;Machinery(NextTime);CarrierPosition=NextAt;', '''Elapsed+=Dt;Machinery(NextTime);
    if(HasReceivingDock()){
        const float A=RackAngle(NextTime);
        PivotRoll+=FMath::Abs(FMath::DegreesToRadians(A-ReceiveYaw))*.799f/.085f;
        ReceiveYaw=A;
    }
    CarrierPosition=NextAt;''')
    s=patch(s,'Machinery(T);RoverPose(Next,Returning&&NextClock', '''Machinery(T);
        if(Returning&&HasReceivingDock()){
            const float A=RackAngle(-2.f)*(1.f-Smooth((NextClock-.55f)/1.48f));
            PivotRoll+=FMath::Abs(FMath::DegreesToRadians(A-ReceiveYaw))*.799f/.085f;
            ReceiveYaw=A;
        }
        RoverPose(Next,Returning&&NextClock''')
    write(f,s)
    f='WayfarerCargoPresentation.cpp'
    s=patch(read(f),'Rover->SetRelativeTransform(FTransform(Tilt,At));','''const FQuat Yaw(FVector::UpVector,FMath::DegreesToRadians(double(Model.ReceiveYaw)));
    const FQuat Body=Tilt*Yaw;
    Rover->SetRelativeTransform(FTransform(Body,At));''')
    s=patch(s,'const auto Local=Tilt.UnrotateVector(Target-At);','const auto Local=Body.UnrotateVector(Target-At);')
    s=patch(s,'Carrier->SetRelativeLocation(CargoAt);','''Carrier->SetRelativeLocationAndRotation(CargoAt,FRotator(0.,Model.ReceiveYaw,0.));''')
    s=patch(s,'C->SetRelativeLocation(Unity(Item.Position));Received.Add(C);','''C->SetRelativeLocation(Unity(Item.Position));
        if(Ship&&!Model.UsesCustomRig()&&FMath::IsNearlyEqual(Item.Position.Y,-1.315f,.001f))
            C->SetRelativeRotation(FRotator(0.,Item.Position.Z>0?-90.:90.,0.));
        Received.Add(C);''')
    s=patch(s,'Wheel->GetAttachParent()->SetRelativeRotation(FQuat(FVector::UpVector,Heading));Wheel->SetRelativeRotation(FQuat(FVector::RightVector,-Roll));','''auto* Axle=Wheel->GetAttachParent();
        const FVector Hub=Axle->GetRelativeLocation();
        const double Sign=(!Model.HasCarrier()?-1.:1.)*FMath::Sign(double(Model.ReceiveYaw));
        const double Azimuth=FMath::Abs(Model.ReceiveYaw)>.03f?FMath::Atan2(Sign*Hub.X,-Sign*Hub.Y):Heading;
        Axle->SetRelativeRotation(FQuat(FVector::UpVector,Azimuth));
        Wheel->SetRelativeRotation(FQuat(FVector::RightVector,-Roll-Model.PivotRoll));''')
    # All fork sections originally sat 1.0 to 1.8 cm below the pallet underside.
    # Raise each liner by its own gap only while carrying, not on withdrawal.
    s=patch(s,'*(Model.Loaded?Reach:Model.Retract)),.095f,-N(D,"z")',
        '''*(Model.Loaded?Reach:Model.Retract)),.095f+((Ship&&!Model.UsesCustomRig())?(.01f+.002f*N(D,"stage"))*(Model.Loaded?Reach:Model.Retract):0.f),-N(D,"z")''')
    s=patch(s,'using namespace WFData;','''namespace WFBerth {void FitServiceCar(AActor&,USceneComponent*);}
using namespace WFData;''')
    s=patch(s,'RoverNodes.Add(FString(TrimKey),Trim);','RoverNodes.Add(FString(TrimKey),Trim);WFBerth::FitServiceCar(*this,Trim);')
    write(f,s)
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'static bool outfit(',unit('transfer_lining.inl')+'\n'+unit('rack_beds.inl')+'\nstatic bool outfit(')
    write(f,patch(s,'highBayMetal(Fixed);','highBayMetal(Fixed);receivingBeds(Owner,Room,Fixed);serviceWalls(Fixed);'))
