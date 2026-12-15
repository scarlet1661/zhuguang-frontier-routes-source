"""Use a descending arc on the two surveyed surface contracts."""
def apply(read,write,unit,patch,version):
    file='WayfarerFlight.cpp'
    s=read(file)
    point='bool FWayfarerFlight::TickSurface(float Delta,bool BoardingStowed)'
    s=patch(s,point,unit('glideslope.inl')+'\n'+point)
    key='    // Include the final landing attitude in the same sweep, before committing it.'
    s=patch(s,key,'''    if(Arriving&&Next.Valid&&(LandingPort==TEXT("agri_surface")||LandingPort==TEXT("mine_surface"))){
        const auto& Landing=Surfaces[LandingPort];
        const FVector3f LocalMeter=State.Position-Berth;
        WFLowFinal::Solution Guide;
        if(WFLowFinal::next(LocalMeter.X,LocalMeter.Y,LocalMeter.Z,Landing.Height,Landing.GateDistance,
                            Landing.DescentSpeed,PropulsionLimit,Landing.AlignSpeed,Delta,Guide)){
            Next.Position=Berth+FVector3f(0.f,Guide.Above,Guide.Along);
            Next.Complete=Next.Position==Berth;
            Next.Speed=(Next.Position-State.Position).Size()/Delta;
            Next.Phase=Guide.Above<=14.f?TEXT("descend"):TEXT("align");
            Proposed.Position=Next.Position;
            Proposed.Pitch=Move(State.Pitch,Guide.Pitch,Delta*.16f);
        }
    }
'''+key)
    write(file,s)

    f='WayfarerWorldReference.cpp'
    s=patch(read(f),'if(Agri.Visible&&AltKm<WFFlightSpace::AgriAtmosphereHeightKm)',
        'if((Agri.Visible||TerrainBody==TEXT("agri_world"))&&!Scene.QuantumPassesMatter&&AltKm<WFFlightSpace::AgriAtmosphereHeightKm)')
    write(f,s)
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'Atmosphere->MultiScatteringFactor=.35;',"""Atmosphere->MultiScatteringFactor=.787;
    Atmosphere->SkyLuminanceFactor=FLinearColor(6.62f,7.13f,7.72f);
    Atmosphere->AerialPespectiveViewDistanceScale=1.18f;""")
    # The six route references remain available for navigation; their physical
    # lenses are attached to surveyed poles. Patrol and orbital marks remain.
    s=patch(s,'const bool Active=S0.Valid&&I<S0.References.Num()&&Quality>0;',"""const bool Marked=S0.Valid&&I<S0.References.Num()&&Quality>0;
        const bool GroundSignal=Marked&&(S0.References[I].Port==TEXT("agri_surface")||S0.References[I].Port==TEXT("mine_surface"))
            &&S0.References[I].Id.Contains(TEXT("/approach/"));
        const bool Active=Marked&&!GroundSignal;""")
    write(f,s)
