"""Calibrate a scanner with an offset lens. Yaw rotates about its bearing, not its eye."""
def install(change,read,unit):
    change('RobotVisual.cpp',
        ('Pan357-=Bench->Observe*FMath::Clamp(Sight357.Rotation().Yaw,-27.,27.);',
         '''// Lateral offset of the tilt axis after the mast rises. The desired
                // ray must pass through the display centre before the sweep is added.
                int32 Eye358=R.FindBoneIndex(TEXT("sensor_tilt"));
                if(Eye358==INDEX_NONE)return false;
                FTransform Mount358=R.GetRefBonePose()[Eye358];
                while((Eye358=R.GetParentIndex(Eye358))!=I){
                    if(Eye358==INDEX_NONE)return false;
                    Mount358=Mount358*R.GetRefBonePose()[Eye358];
                }
                const double Side358=(Mount358*Now[I]).GetLocation().Y-Now[I].GetLocation().Y;
                const double Ratio358=Side358/FMath::Max(1.,Sight357.Size2D());
                const double Bearing358=Sight357.Rotation().Yaw-FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Ratio358,-1.,1.)));
                Pan357-=Bench->Observe*FMath::Clamp(Bearing358,-27.,27.);'''))
    change('EngineerPawn.cpp',
        ('''    if(FMath::Abs(Delta.Z)>120||Delta.SizeSquared2D()>150*150){EndYield();return;}
    if(RobotGround&&!Yielding){
        Yielding=true;Blocked=true;WorkClock=0;YieldClock=.32;
        Route.Empty();PlannedTarget.Empty();return;
    }''',unit('side358.inl').rstrip()),
        ('if(PlannedTarget==WantedStation&&FVector::Dist2D(WorkPoint,Datum357)<7.)',
         'if((PlannedTarget==WantedStation||Yielding)&&FVector::Dist2D(WorkPoint,Datum357)<7.)'))
