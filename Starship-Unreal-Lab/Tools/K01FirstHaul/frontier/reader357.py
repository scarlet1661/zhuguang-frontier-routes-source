"""Keep the working arm keyed to the service face; point the optical mast at the actual reader."""
def install(change,read,unit):
    gap='        double Work=0, Observe=0, Pan=0;\n'
    change('BenchMotion.h',(gap,gap+"        bool Reading=false;\n        double ReadSeconds=0;\n        FVector ReadTarget=FVector::ZeroVector;\n"))
    change('RobotVisual.cpp',
        ('if(Name==TEXT("sensor_pan")){Axis=FVector(0,0,-1);Radians=FMath::DegreesToRadians(Bench?Bench->Pan:P.SensorPan);}',
         '''if(Name==TEXT("sensor_pan")){
            double Pan357=Bench?Bench->Pan:P.SensorPan;
            if(Bench&&Bench->Reading){
                const auto Sight357=C.GetComponentTransform().InverseTransformPosition(Bench->ReadTarget)-Now[I].GetLocation();
                Pan357-=Bench->Observe*FMath::Clamp(Sight357.Rotation().Yaw,-27.,27.);
            }
            Axis=FVector(0,0,-1);Radians=FMath::DegreesToRadians(Pan357);
        }'''),
        ('if(Name==TEXT("sensor_tilt")){Axis=FVector(0,1,0);Radians=FMath::DegreesToRadians(Bench?Mast[2]:P.SensorTilt);}',
         '''if(Name==TEXT("sensor_tilt")){
            double Tilt357=Bench?Mast[2]:P.SensorTilt;
            if(Bench&&Bench->Reading){
                const auto Sight357=C.GetComponentTransform().InverseTransformPosition(Bench->ReadTarget)-Now[I].GetLocation();
                Tilt357=-Bench->Observe*FMath::Clamp(Sight357.Rotation().Pitch,-30.,24.);
            }
            Axis=FVector(0,1,0);Radians=FMath::DegreesToRadians(Tilt357);
        }'''))
    change('EngineerPawn.cpp',
        ('''if(!Authorized&&!CabinConfigured){
            const double Sweep=Target==TEXT("cargo")?10.:4.;
            Bench.Pan=Sweep*Bench.Observe*FMath::Sin(2.*PI*FMath::Min(1.,StatusClock+Dt));
        }''',unit('read357.inl').rstrip()),
        ('Arrived=AdvanceToDriveConsole(Dt,Bench.Work>0.&&!Mechanical,Mechanical);',unit('fit357.inl').rstrip()),
        ('if(Ready&&RobotBody){','''if(Ready&&RobotBody&&Authorized&&!CabinConfigured&&Target==TEXT("engineering")&&Runtime->Engineer.Get()==this&&WFCold::Broken(Runtime->Game->Session.Data())){
        const FVector Predicted357=RobotGroundTransform().TransformPosition(FVector(50.,21.4750004,123.5237045));
        const double Gap357=FVector::DotProduct(Predicted357-ProbeContact,FVector(.09801647,-.99518472,0.));
        if(Gap357<.15||Gap357>5.){
            Ready=false;Blocked=true;RobotBlockReason=TEXT("检修探针未对准");
        }
    }
    if(Ready&&RobotBody){'''))
