"""T0021, ZG-DESK-122. One ground from orbit to the pad: the globe, the land round the two surface ports and the flight between them."""
def install(change, read, unit):
    # The ports stand on TerrainDatumMetres, the globe was drawn a kilometre lower.
    change('WorldReference.cpp',
        ('        const double Radius=B.RadiusMetres+(PlanetSurface&&WFPlanetSurface::Find(B.Id)?WFPlanetSurface::TerrainDatumMetres:0.);\n',
         '        // ZG-DESK-122. The ports and the land round them stand on the datum, and the globe is drawn to it as well: one\n'
         '        // ground from orbit to the pad. An eye that dips below it, low over the sunken rim, keeps ground a metre beneath.\n'
         '        double Radius=B.RadiusMetres;\n'
         '        if(WFPlanetSurface::Find(B.Id))Radius+=FMath::Clamp((Direction(B.CenterMetres-S.ShipSystemMetres)-Eye*.01).Size()-Radius-1.,0.,WFPlanetSurface::TerrainDatumMetres);\n'),
        # The moment a planet gives way to the quantum picture stays where it was.
        ('D.Visible=!(S.QuantumPassesMatter&&D.DistanceMetres-Radius<400000.);',
         'D.Visible=!(S.QuantumPassesMatter&&D.DistanceMetres-B.RadiusMetres<400000.);'),
    )
    # Charging over a surface port is ordinary flight too: port and hills stay until the ship really leaves.
    change('GameplayStellar.cpp',
        ('P.Smooth->RecordRules>=6&&S0.Running&&\n',
         '(P.Smooth->RecordRules>=6||WFCatalog::IsSurface(P.Route.Origin))&&S0.Running&&\n'),
        # A ship stopped by the ground still answers the helm, as it did where the old floor stopped it.
        ('Keys.Way104=0;Preview.State=From;if(P.Smooth)WFSmoothFlight::EmergencyStop(P,Preview.State);else {Preview.State.Running=false;Preview.State.Speed=0;}Preview.Blocked=true;\n',
         'Keys.Way104=0;const auto Bow=Preview.State.Smooth;Preview.State=From;if(P.Smooth)WFSmoothFlight::EmergencyStop(P,Preview.State);else {Preview.State.Running=false;Preview.State.Speed=0;}Preview.Blocked=true;\n'
         '        // 448: only at a planet floor. Keep station and in-orbit collision response unchanged. With the\n'
         '        // throttle held open a bow that points at the ground could never be raised again.\n'
         '        if(Bow&&Bow->Mode==WFSmoothFlight::EMode::Manual&&From.Smooth&&WFStellar::Bodies().ContainsByPredicate(\n'
         '            [&](const auto& Body){return (From.Smooth->Position-Body.Center).Size()<Body.Radius+1020.;})){\n'
         '            auto Turn=Preview.State;Turn.Smooth=MakeShared<WFSmoothFlight::FControl>(*Turn.Smooth);\n'
         '            Turn.Smooth->Forward=Bow->Forward;Turn.Smooth->Up=Bow->Up;WFSmoothFlight::EmergencyStop(P,Turn);\n'
         '            if(!StellarClearance||StellarClearance(P,From,Turn))Preview.State=Turn;\n'
         '        }\n'),
    )
    # The port's own flight ends its pitch at .8f, a hair above the .8 a route may start with: a pilot who left with the
    # bow at the stop was thrown back 46 metres with a failed save.
    change('SessionStellar.cpp',
        ('WFTransit::FState Step{0,!Manual,FVector3d::ZeroVector,Gate.Yaw,Gate.Pitch,Manual?Speed:0};',
         'WFTransit::FState Step{0,!Manual,FVector3d::ZeroVector,Gate.Yaw,FMath::Clamp(double(Gate.Pitch),-.8,.8),Manual?Speed:0};'),
    )
    # The ground that is drawn is also the ground that stops a dive.
    change('GameRuntime.cpp',
        ('AWayfarerGameRuntime::AWayfarerGameRuntime(){PrimaryActorTick.bCanEverTick=true;',
         unit('landmark122_ground.inl') + 'AWayfarerGameRuntime::AWayfarerGameRuntime(){PrimaryActorTick.bCanEverTick=true;'),
        ('auto DistantClear=[&](){return !Stations->PlanetSurfaceCandidate()||WFPlanetSurface::ClearSegment(WorldFrom,WorldTo,20.);};',
         'auto DistantClear=[&](){return OverGround122(FString(),To,WorldFrom,WorldTo)&&(!Stations->PlanetSurfaceCandidate()||WFPlanetSurface::ClearSegment(WorldFrom,WorldTo,20.));};'),
        ('FWayfarerFlight Guard;Guard.State=B;if(!Guard.LocalSafe(B.Position))return false;',
         'FWayfarerFlight Guard;Guard.State=B;if(!Guard.LocalSafe(B.Position)||!OverGround122(Id,To,WorldFrom,WorldTo))return false;'),
        ('return Stations&&Stations->SurfaceClearance(A,B);',
         'return Stations&&OverGround122(A,B)&&Stations->SurfaceClearance(A,B);'),
    )
