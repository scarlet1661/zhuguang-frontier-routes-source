"""Measure a standing eye moving through the furnished living deck, in the private audit client."""
def stage(source):
    path = source / "HelmInstallAudit.inl"
    data = path.read_text(encoding="utf8")
    anchors = {
        "    FVector E=Vec(Eye),T=Vec(Target);": '''    FVector E=Vec(Eye),T=Vec(Target);
    const bool Walking=D->HasField(TEXT("endEye"));
    static int32 MeasuredEyeMoves=0;
    static double TravelCm=0.;
    static FVector PrevEye=FVector::ZeroVector;
    if(Walking){
        if(!B(D,"standing") || B(D,"continuous") || PerfSampleTarget<3
           || A(D,"endEye").Num()!=3 || A(D,"endAim").Num()!=3)return Finish(false);
        const double U=FMath::Clamp(double(WarmFrames-WarmupTarget+1)/(PerfSampleTarget-1),0.,1.);
        const double Alpha=U*U*(3.-2.*U);
        E=FMath::Lerp(E,Vec(A(D,"endEye")),Alpha);
        T=FMath::Lerp(T,Vec(A(D,"endAim")),Alpha);
    }''',
        "    const double NowSec=FPlatformTime::Seconds();": '''    if(Walking){
        const FVector RenderEye=PC->PlayerCameraManager->GetCameraLocation();
        if(WarmFrames==0){MeasuredEyeMoves=0;TravelCm=0.;PrevEye=RenderEye;}
        if(WarmFrames>=WarmupTarget-1 && WarmFrames<WarmupTarget+PerfSampleTarget-1){
            const double Step=FVector::Dist(RenderEye,PrevEye);
            if(Step>KINDA_SMALL_NUMBER)++MeasuredEyeMoves;
            TravelCm+=Step;
        }
        PrevEye=RenderEye;
    }
    const double NowSec=FPlatformTime::Seconds();''',
        "        Samples.Add(V(SampleObj).Data);": '''        if(Walking){
            const auto Perf=M(SampleObj,"perf");
            const auto* Capsule=Pilot.GetCapsuleComponent();
            FVector Start=Vec(Eye),End=E;
            Start.Z=End.Z=92.;
            FHitResult Hit;
            FCollisionQueryParams Query(SCENE_QUERY_STAT(K01MovingWalk),false,&Pilot);
            const bool Blocked=Pilot.GetWorld()->SweepSingleByChannel(Hit,Start,End,FQuat::Identity,ECC_Pawn,
                FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight()),Query);
            Perf->SetBoolField(TEXT("pathBlocked"),Blocked);
            Perf->SetStringField(TEXT("blockingComponent"),GetNameSafe(Hit.GetComponent()));
            Perf->SetNumberField(TEXT("eyeMoves"),MeasuredEyeMoves);
            Perf->SetNumberField(TEXT("eyeTravelCm"),TravelCm);
            Perf->SetNumberField(TEXT("endpointErrorCm"),FVector::Dist(PrevEye,Vec(A(D,"endEye"))));
            Perf->SetNumberField(TEXT("wallFrameMsP99"),Percentile(WallMsSamples,.99));
            int32 Late=0;
            for(const double Ms:WallMsSamples)if(Ms>1000./60.)++Late;
            Perf->SetNumberField(TEXT("framesOver60Hz"),Late);
            FTextureMemoryStats Memory;
            RHIGetTextureMemoryStats(Memory);
            Perf->SetNumberField(TEXT("streamingTextureBytes"),double(Memory.StreamingMemorySize));
            Perf->SetNumberField(TEXT("nonStreamingTextureBytes"),double(Memory.NonStreamingMemorySize));
        }
        Samples.Add(V(SampleObj).Data);'''
    }
    for old,new in anchors.items():
        if data.count(old)!=1:
            raise ValueError((path,old))
        data=data.replace(old,new)
    path.write_text(data,encoding="utf8")
