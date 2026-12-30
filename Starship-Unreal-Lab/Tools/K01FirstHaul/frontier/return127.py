"""T0099, ZG-DESK-127. The way back to the route (C) keeps clear of the ground: over the hills and along the curve of the planet."""
def install(change, read, unit):
    # The height grid of the land was hidden in the function that draws it.
    change('HangarSigns.cpp',
        ('    static void landscape(Metal& Landscape,bool Ore){\n', ''),
        ('        const auto* dat=Ore?Cutaway:Crops;\n', '    static void landscape(Metal& Landscape,bool Ore){\n        const auto* dat=Ore?Cutaway:Crops;\n'),
        ('namespace WFMill{ bool Mount(AWayfarerWorld&,USceneComponent*,UProceduralMeshComponent*); }\n',
         unit('return127_land.inl') + 'namespace WFMill{ bool Mount(AWayfarerWorld&,USceneComponent*,UProceduralMeshComponent*); }\n'),
    )
    change('SmoothFlight.cpp',
        ('using namespace WFData;\nusing namespace WFSmoothFlight;\n',
         'namespace WFLand127{double Top(bool Ore,double Back,double Right,double Reach);}\nusing namespace WFData;\nusing namespace WFSmoothFlight;\n'),
        ('bool Auto(const FControl& C){', unit('return127_way.inl') + 'bool Auto(const FControl& C){'),
        # Above one the start rate of a way back is its height, and only a hard stop is shorter than two seconds. No other mode keeps them.
        ('    const auto& C=*S.Smooth;S.Running=Auto(C);',
         '    auto& C=*S.Smooth;if(C.Mode!=EMode::Rejoin)C.StartRate=FMath::Min(C.StartRate,1.);if(C.Mode!=EMode::BrakeManual)C.Length=FMath::Max(C.Length,2.);S.Running=Auto(C);'),
        ('    if(!Clear(P,C.Position,Goal)){C.Mode=EMode::Manual;',
         '    // Straight back as before if nothing stands in the way. Otherwise over the land.\n'
         '    double Rule=FMath::Min(C.StartRate,1.),Length=FMath::Max(2.,1.875*(C.Position-Goal).Size()/90.);\n'
         '    if((!Clear(P,C.Position,Goal)||!Straight127(C.Position,Goal))&&!Plan127(C.Position,Goal,Rule,Length)){C.Mode=EMode::Manual;'),
        ('    else {Begin(C,EMode::Rejoin,S.Elapsed,FMath::Max(2.,1.875*(C.Position-Goal).Size()/90.));C.Goal=Goal;}\n',
         '    else {Begin(C,EMode::Rejoin,S.Elapsed,Length);C.StartRate=Rule;C.Goal=Goal;}\n'),
        ('    if(C.Mode==EMode::BrakeRoute||C.Mode==EMode::BrakeManual)return;\n',
         '    if(C.Mode==EMode::BrakeRoute||(C.Mode==EMode::BrakeManual&&(!Want||Stops127(C,C.StartPosition+C.StartVelocity*(C.Length*.5)))))return;\n'),
        ('Begin(C,EMode::BrakeManual,S.Elapsed,FMath::Max(2.,1.875*C.Velocity.Size()/60.));return;}',
         'Begin(C,EMode::BrakeManual,S.Elapsed,Want?Stop127(C):FMath::Max(2.,1.875*C.Velocity.Size()/60.));return;}'),
        ('||C.Length<2||C.Length>1.e8||', '||C.Length<(C.Mode==EMode::BrakeManual?.5:2.)||C.Length>1.e8||'),
        ('||C.StartRate<0||C.StartRate>1||', '||C.StartRate<0||(C.StartRate>1&&C.Mode!=EMode::Rejoin)||'),
        ('        else {if((C.Goal-Pose(P,S.Elapsed).Position).Size()>.001||!Clear(P,C.StartPosition,C.Goal))return false;',
         '        else if((C.Goal-Pose(P,S.Elapsed).Position).Size()>.001)return false;\n'
         '        else if(C.StartRate>1){FWay127 Way(C.StartPosition,C.Goal,C.StartRate);if(!Way.Take(C.Length))return false;FVector3d Ahead,Up;Way.At(C.Age,Pos,Vel,Ahead,Up);Vel*=C.RouteRate;}\n'
         '        else {if(!Clear(P,C.StartPosition,C.Goal))return false;'),
        ('    double Remaining=Delta;\n',
         '    // A straight way out of an older record may lead into the ground. Stop before it and find a new one.\n'
         '    if(C.Mode==EMode::Rejoin&&C.StartRate<=1&&Above127(C.Position+(C.Goal-C.Position).GetClampedToMaxSize(C.Velocity.Size()*(3.+Delta)))<0&&!Straight127(C.StartPosition,C.Goal)){\n'
         '        C.TargetAuto=true;Begin(C,EMode::BrakeManual,R.Elapsed,Stop127(C));\n'
         '    }\n'
         '    double Remaining=Delta;\n'),
        ('            else if(C.Mode==EMode::Rejoin){\n',
         '            else if(C.Mode==EMode::Rejoin&&C.StartRate>1){\n'
         '                FWay127 Way(C.StartPosition,C.Goal,C.StartRate);Way.Take(C.Length);FVector3d Ahead,Up;Way.At(C.Age,C.Position,C.Velocity,Ahead,Up);C.Velocity*=C.RouteRate;\n'
         '                const auto Target=Pose(P,R.Elapsed);const auto Q=Way.Bow(C.Age,C.Length,Quat(C.StartForward,C.StartUp),Quat(Target.Forward,Target.Up)).GetNormalized();\n'
         '                C.Forward=Q.GetAxisX();C.Up=Q.GetAxisZ();\n'
         '            }\n'
         '            else if(C.Mode==EMode::Rejoin){\n'),
        # Recompute the chosen arc and bow at the save boundary, not at every physics step.
        ('    // Exact canonical projection catches contradictory duplicated fields/types.',
         '''    if(C.Mode==EMode::Rejoin&&C.StartRate>1.){
        double Height=0.,Seconds=0.;
        if(!C.TargetAuto||!Plan127(C.StartPosition,C.Goal,Height,Seconds)
           ||FMath::Abs(C.StartRate-Height)>.001||FMath::Abs(Seconds-C.Length)>1.e-6)return false;
        FWay127 Way(C.StartPosition,C.Goal,C.StartRate);if(!Way.Take(C.Length))return false;
        const auto Target=Pose(CP,CS.Elapsed);
        const auto Aim=Way.Bow(C.Age,C.Length,Quat(C.StartForward,C.StartUp),Quat(Target.Forward,Target.Up)).GetNormalized();
        if(!C.Forward.Equals(Aim.GetAxisX(),1.e-8)||!C.Up.Equals(Aim.GetAxisZ(),1.e-8))return false;
    }
    // Exact canonical projection catches contradictory duplicated fields/types.'''),
        ('double WFSmoothFlight::RemainingSeconds(',
         unit('return127_rise.inl') + 'double WFSmoothFlight::RemainingSeconds('),
    )
    change('GameRuntime.cpp',
        ('// That holds for a hand on the helm. The autopilot flies a straight line home, which far out may cut the curve of the\n'
         '// planet, and C has to bring the ship back from everywhere.\n',
         '// ZG-DESK-127. The way back (C) keeps to that as well. Only a ship that an older version left under the ground may\n'
         '// finish the autopilot\'s stop down there. Then it climbs.\n'
         'namespace WFSmoothFlight{bool Rising127(const WFTransit::FState& From,const WFTransit::FState& To,FVector3d Low,FVector3d High);}\n'),
        ('    return (Step.Smooth&&Step.Smooth->Mode==WFSmoothFlight::EMode::Rejoin)||OverGround122(Near,From,To);\n',
         '    return OverGround122(Near,From,To)||(Step.Smooth&&Step.Running&&Step.Smooth->Mode==WFSmoothFlight::EMode::BrakeManual\n'
         '        &&!WFPlanetSurface::ClearSegment(Step.Smooth->StartPosition,Step.Smooth->StartPosition,0.)\n'
         '        &&!WFPlanetSurface::ClearSegment(From,From,0.));\n'),
        ('        const bool Clear=Stations->SurfaceClearance(A,B,Plan.Smooth?&RA:nullptr,Plan.Smooth?&RB:nullptr);\n',
         '        const auto Hull=Stations->NavigationHull();\n'
         '        const bool ExitSoil=Plan.Smooth&&WFSmoothFlight::Rising127(From,To,Hull.Min*.01,Hull.Max*.01);\n'
         '        const bool Clear=Stations->SurfaceClearance(A,B,Plan.Smooth?&RA:nullptr,Plan.Smooth?&RB:nullptr,ExitSoil);\n'),
    )
    # A ship that already intersects the local terrain can climb out. Apron access,
    # piers and every other blocking component must still pass their normal checks.
    change('World.h',
        ('const FQuat* FromRotation=nullptr,const FQuat* ToRotation=nullptr) const;',
         'const FQuat* FromRotation=nullptr,const FQuat* ToRotation=nullptr,bool ExitSoil=false) const;'))
    change('SurfacePort.cpp',
        ('const FQuat* FromRotation,const FQuat* ToRotation) const',
         'const FQuat* FromRotation,const FQuat* ToRotation,bool ExitSoil) const'),
        ('    return !GetWorld()->SweepSingleByObjectType(Hit,Start,End,Frame.GetRotation()*A,Objects,FCollisionShape::MakeBox(Half+FVector(Inflation)),SurfaceQuery);',
         '''    const auto Box=FCollisionShape::MakeBox(Half+FVector(Inflation));
    if(!GetWorld()->SweepSingleByObjectType(Hit,Start,End,Frame.GetRotation()*A,Objects,Box,SurfaceQuery))return true;
    const auto* Ground=Hit.GetComponent();
    if(!ExitSoil||!Ground||Ground->GetOwner()!=this||!Ground->ComponentHasTag(TEXT("LocalCatchment")))return false;
    FCollisionQueryParams ExitQuery=SurfaceQuery;
    ExitQuery.AddIgnoredComponent(Ground);
    return !GetWorld()->SweepSingleByObjectType(Hit,Start,End,Frame.GetRotation()*A,Objects,Box,ExitQuery);'''))

def reuse_envelope(change):
    change('SmoothFlight.cpp',
        ('bool Auto(const FControl& C){', '''// Only the deterministic terrain envelope is reusable. The pilot's motion,
// attitude and requested timing are checked independently on every restore.
bool Envelope468(FVector3d Start,FVector3d Goal,double& Height,double& Seconds){
    struct FStamp {
        FVector3d From,To;
        double Level=0.,Time=0.;
    };
    static thread_local FStamp Last{};
    if(Last.Time>0.&&Last.From==Start&&Last.To==Goal){
        Height=Last.Level;Seconds=Last.Time;return true;
    }
    if(!Plan127(Start,Goal,Height,Seconds))return false;
    Last={Start,Goal,Height,Seconds};
    return true;
}
bool Auto(const FControl& C){'''),
        ('if(!C.TargetAuto||!Plan127(C.StartPosition,C.Goal,Height,Seconds)',
         'if(!C.TargetAuto||!Envelope468(C.StartPosition,C.Goal,Height,Seconds)'))
