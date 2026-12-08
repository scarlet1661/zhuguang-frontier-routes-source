bool AWayfarerMechanisms::BeginVentService(ACharacter* Person){
    if(!CanReachVent(Person)||!RoofVentRequested||RoofVentTravel<.999f||VentServiceClock>=0)return false;
    for(const TCHAR* Id:{TEXT("Vent937Cartridge"),TEXT("Vent937Spare"),TEXT("Vent937Thumb"),TEXT("Vent937Disconnect")})
        if(!Nodes.Contains(Id))return false;
    VentServiceClock=0;
    return true;
}

void AWayfarerMechanisms::StepVentService(float Dt){
    if(VentServiceClock<0)return;
    const bool Interrupt=!Docked||!Landed;
    const double T=Interrupt?0.:double(VentServiceClock+Dt);
    const FVector Socket=@Cartridge@,Thumb=@Thumb@;
    const double Isolated=RoofAccess::Ease(T,.60,1.10)-RoofAccess::Ease(T,6.05,6.55);
    const double Released=RoofAccess::Ease(T,1.15,1.65)-RoofAccess::Ease(T,5.52,5.98);
    Nodes[TEXT("Vent937Disconnect")]->SetRelativeRotation(FRotator(0,90.*Isolated,0));
    Nodes[TEXT("Vent937Thumb")]->SetRelativeLocation(Thumb+FVector(0,-3.8*Released,0));
    auto* Old=Nodes[SpareInSocket?TEXT("Vent937Spare"):TEXT("Vent937Cartridge")];
    auto* Fresh=Nodes[SpareInSocket?TEXT("Vent937Cartridge"):TEXT("Vent937Spare")];
    const FVector Clear(0,0,16),ToHand(28,-105,30);
    const double Unseat=RoofAccess::Ease(T,1.72,2.35),Carry=RoofAccess::Ease(T,2.36,3.27);
    const double Offer=RoofAccess::Ease(T,3.75,4.72),Seat=RoofAccess::Ease(T,4.74,5.47);
    Old->SetRelativeLocation(Socket+Unseat*Clear+Carry*ToHand);
    Old->SetVisibility(T<3.30);
    Fresh->SetRelativeLocation(Socket+(1.-Seat)*Clear+(1.-Offer)*ToHand);
    Fresh->SetVisibility(T>=3.72);
    if(Interrupt||T>=7.75){
        if(!Interrupt)SpareInSocket=!SpareInSocket;
        Old->SetRelativeLocation(Socket);
        Fresh->SetRelativeLocation(Socket);
        Old->SetVisibility(Interrupt);Fresh->SetVisibility(!Interrupt);
        VentServiceClock=-1;
    }else VentServiceClock=T;
}
