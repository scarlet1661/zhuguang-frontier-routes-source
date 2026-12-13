"""Give the new port wheel two outbound lanes. Never reinterpret an old voyage.
The departure leg is part of the signed route. Manual entry, return-to-origin,
interceptions and previously signed plans keep the gate they actually used.
"""
def install(read,write,unit,patch,version):
    def replace(f,edits):
        s=read('Wayfarer'+f)
        for e,r in edits:s=patch(s,e,r)
        write('Wayfarer'+f,s)

    replace('StellarTransit.h',[
        ('TSharedPtr<WFFlightPath::FPath> Smooth;', '''TSharedPtr<WFFlightPath::FPath> Smooth;
    bool OuterGate=false;''')])
    declaration='WFTransit::FPlan Plan(const FString& Origin,const FString& Destination,FVector3d Entry,bool Manual'
    replace('QuantumNavigation.h',[
        (declaration+'=false);',declaration+'''=false,bool OuterGate=false);
WAYFARERRUNTIME_API bool OuterGateAvailable(const FString& Origin,const FString& Destination,FVector3d Entry);''')])
    replace('QuantumNavigation.cpp',[
        (declaration+'){','''bool OuterGateAvailable(const FString& Origin,const FString& Destination,FVector3d Entry){
    // Only the new K01 take-off from the inner basin uses these two surveyed arcs.
    return Origin==TEXT("haven") && (Destination==TEXT("relay") || Destination==TEXT("meadow")) &&
        AdmitEntry(Origin,Entry,false) && Entry.Z>=-105.;
}
'''+declaration+''',bool OuterGate){
    if(OuterGate && (Manual || !OuterGateAvailable(Origin,Destination,Entry)))return {};'''),
        ('const auto Enter=Start-A->Frame.Back*60.;','''// Station frame X is ship-right, Y is up, -Z is outbound.
    // The two rays leave the harbour through different apertures.
    const bool OverWheel=Destination==TEXT("meadow");
    const auto Gate=OverWheel?FVector3d(0.,198.,-234.):FVector3d(-26.,6.,-290.);
    P.OuterGate=OuterGate;
    const auto Enter=OuterGate?A->Frame.ToSystem(Gate):Start-A->Frame.Back*60.;'''),
        ('P.EscapeSeconds=4.5;P.RapidQuantum=true;','P.EscapeSeconds=OuterGate?(OverWheel?8.:7.):4.5;P.RapidQuantum=true;')])
    replace('StellarTransit.cpp',[
        ('{"rules",P.RapidQuantum?6:P.ReturnStart.IsSet()?5:', '{"rules",P.OuterGate?7:P.RapidQuantum?6:P.ReturnStart.IsSet()?5:'),
        ('const bool Rapid=Equal(Get(D,"rules"),V(6).Data);','''const bool Outer=Equal(Get(D,"rules"),V(7).Data);
    const bool Rapid=Outer||Equal(Get(D,"rules"),V(6).Data);'''),
        ('WFQuantumNavigation::Plan(Origin,Target,Entry,B(D,"manualEntry"))',
         'WFQuantumNavigation::Plan(Origin,Target,Entry,B(D,"manualEntry"),Outer)')])
    replace('FlightPath.cpp',[
        ('WFQuantumNavigation::Plan(Legacy.Route.Origin,Legacy.Route.Destination,Legacy.Entry,Legacy.ManualEntry)',
         'WFQuantumNavigation::Plan(Legacy.Route.Origin,Legacy.Route.Destination,Legacy.Entry,Legacy.ManualEntry,Legacy.OuterGate)'),
        ('R.Pieces.Add(Curve(A->Frame.ToSystem(Legacy.Entry),Points[0],{}, {},0,Legacy.EscapeSeconds));',
         '''// This quintic joins the measured launch speed and zero acceleration.
        // Both the swept-volume check below and the pilot use these same controls.
        const auto InitialVelocity=Legacy.OuterGate?-A->Frame.Back*(120./4.5):FVector3d::ZeroVector;
        R.Pieces.Add(Curve(A->Frame.ToSystem(Legacy.Entry),Points[0],InitialVelocity,{},0,Legacy.EscapeSeconds));'''),
        ('for(auto& C:R.Pieces){C.StartForward=EndDirection(C,false);',
         '''for(auto& C:R.Pieces){
            // Roll datum for the quantum attitude is the station's lift axis.
            // Do not roll through the intermediate vertical velocity vector.
            if(Legacy.OuterGate && &C==&R.Pieces[1]){
                PreviousForward=-A->Frame.Back;
                PreviousUp=A->Frame.Up;
            }
            C.StartForward=EndDirection(C,false);'''),
        ('P.RecordRules>=5 && Found==&P.Pieces[0]','P.RecordRules>=5 && !P.Legacy.OuterGate && Found==&P.Pieces[0]')])
    replace('SessionStellar.cpp',[
        ('auto Plan=RapidQuantumCandidate?WFQuantumNavigation::Plan(Origin,S(State,"destination"),Entry,Manual)',
         '''const bool OverHarbour=RapidQuantumCandidate&&!Manual&&FMath::Abs(Speed-120./4.5)<.01&&
        S(M(M(State,"voyage"),"interception"),"phase")!=TEXT("armed")&&
        WFQuantumNavigation::OuterGateAvailable(Origin,S(State,"destination"),Entry);
    auto Plan=RapidQuantumCandidate?WFQuantumNavigation::Plan(Origin,S(State,"destination"),Entry,Manual,OverHarbour)''')])
    replace('RoutePreview.cpp',[
        ('WFQuantumNavigation::Plan(Origin,Destination,Entry);Route=P.Route;',
        'WFQuantumNavigation::Plan(Origin,Destination,Entry,false,WFQuantumNavigation::OuterGateAvailable(Origin,Destination,Entry));Route=P.Route;')])
