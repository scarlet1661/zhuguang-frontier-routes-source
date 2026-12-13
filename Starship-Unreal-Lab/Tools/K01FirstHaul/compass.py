"""K01 pilot's glass. One snapshot across course, braking and bay weight."""
from pathlib import Path

HERE=Path(__file__).resolve().parent

def install(read,write,unit,patch,version):
    name='WayfarerInterface225.h'
    write(name,patch(read(name),'double Heading=0;',"""double Heading=0,Bank=0;
        bool HasBerthPlot=false;
        double TurnGate=0;
        FVector3f BerthDelta=FVector3f::ZeroVector;"""))
    name='WayfarerInterface225.cpp'
    s=read(name)
    marker='R.Heading=FRotator::ClampAxis(-FMath::RadiansToDegrees(F.State.Yaw));'
    s=patch(s,marker,marker+"""
        R.Bank=-double(F.State.Roll);
    """)
    marker='R.Offset=S0.Offset.Size();'
    s=patch(s,marker,marker+"""
        if(P.Smooth){
            const auto Basis=WFSmoothFlight::Rotation(P,S0,G.LocalSceneContext());
            const auto Forward=Basis.GetForwardVector();
            R.Heading=FRotator::ClampAxis(FMath::RadiansToDegrees(FMath::Atan2(Forward.Y,Forward.X)));
            R.Pitch=FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Forward.Z,-1.,1.)));
            R.Bank=FMath::Atan2(Basis.GetRightVector().Z,Basis.GetUpVector().Z);
        }else{
            R.Heading=FRotator::ClampAxis(-FMath::RadiansToDegrees(S0.Yaw));
            R.Bank=0.;
        }
    """)
    anchor='R.EncounterOwnsHelm='
    s=patch(s,anchor,"""if(!F.State.StellarTransfer && R.Segment==TEXT("approach") && R.Guide.Valid && R.Guide.Kind==TEXT("berth")
            && !WFCatalog::IsSurface(F.Destination)){
            // WFApproach deliberately serves manual pilots alone. A reversing
            // plot needs the true translation while the autopilot is active.
            R.BerthDelta=F.State.Position-FWayfarerFlight::Port(F.Destination);
            R.TurnGate=FWayfarerFlight::OuterBerthMetres;
            R.HasBerthPlot=!R.BerthDelta.ContainsNaN() && R.BerthDelta.Z<=0.f;
        }
        """+anchor)
    write(name,s)
    name='WayfarerInstrument225.h'
    s=read(name)
    s=patch(s,'Key+=V.ContractDestination+',"""if(Flightdeck)Key+=FString::Printf(TEXT("|%.3f|%.1f|%d|%.1f|%.1f|%s"),V.Bank,V.Heading,V.HasBerthPlot,V.BerthDelta.X,V.BerthDelta.Z,*V.Next);
        Key+=V.ContractDestination+""")
    s=patch(s,'if(LocalBerth(S)){','if(LocalBerth(S)){\n'+(HERE/'dock_scope.inl').read_text('utf8'))
    s=patch(s,'Index==2 && !S.Cold && !S.Remaining','Index==2 && !S.Cold')
    write(name,s)
    name='WayfarerKestrelDisplayFace.inl'
    s=read(name)
    lo=s.index('constexpr double X0=467,')
    hi=s.index('}else if(Index==1){',lo)
    s=s[:lo]+(HERE/'inclination.inl').read_text('utf8')+s[hi:]
    lo=s.index('}else if(Index==2){')+len('}else if(Index==2){')
    hi=s.index('}else{',s.index('Text(48,486,',lo))
    s=s[:lo]+'\n'+(HERE/'trim_sheet.inl').read_text('utf8')+s[hi:]
    # Do not portray a drive's docking limit as a limit on quantum speed.
    s=patch(s,'FString::Printf(TEXT("%.1f / %.0f m/s"),S.Speed,S.Limit)','FString::Printf(TEXT("货舱  %d / %d U"),S.Units,S.Capacity)')
    write(name,s)
    name='WayfarerKestrelHelm.cpp'
    write(name,patch(read(name),'*Key==TEXT("instrument0") ?','(*Key==TEXT("instrument0") || *Key==TEXT("instrument2") || *Key==TEXT("instrument3")) ?'))
    name='WayfarerCabinPresentation.cpp'
    s=read(name)
    # A changing number is shown on exactly one panel, and the same sampled
    # pose/age drives all Kestrel flight instruments. Legacy cabins keep 10 Hz.
    anchor='if(J==0&&!FlightDue&&Surface.Text.StartsWith('
    s=patch(s,anchor,'if(HelmModuleCount<1&&J==0&&!FlightDue&&Surface.Text.StartsWith(')
    write(name,s)
