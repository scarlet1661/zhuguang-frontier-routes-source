"""Connect trajectory, optics, glass return, and engine room at the snapshot."""
def apply(read,write,unit,patch,version):
    f='WayfarerTransitPresentation.h'
    s=patch(read(f),'struct FSnapshot\n{',unit('sail_motion.inl')+'\nstruct FSnapshot\n{\n    FPassage Passage;')
    write(f,s)
    f='WayfarerTransitPresentation.cpp'
    s=patch(read(f),'    R.Animate=R.ShowQuantum&&!R.Suspended;', '''    if(R.ShowQuantum){
        double Along=-1., Rate=-1.;
        const int Segment=R.QuantumPhase==TEXT("charge")?1:R.QuantumPhase==TEXT("cruise")?2:3;
        double ClockRatio=R.PhaseProgress;
        if(Segment==2&&!Flight.State.InterstellarTransfer&&P.RapidQuantum&&P.Route.Points.Num()>=2){
            // The rapid route is a straight span in system coordinates. Project
            // the actual position, including the braking and recovery portions.
            const FVector3d Span=P.Route.Points.Last()-P.Route.Points[0];
            if(Span.SizeSquared()>1.){
                Along=(WFTransit::Position(P,S)-P.Route.Points[0]).Dot(Span)/Span.SizeSquared();
                if(S.Smooth.IsValid())Rate=S.Speed*P.Route.CruiseSeconds/Span.Size();
                ClockRatio=(S.Elapsed-P.EscapeSeconds-P.Route.ChargeSeconds)/P.Route.CruiseSeconds;
            }
        }
        R.Passage=WFTransitPresentation::FPassage::At(Segment,ClockRatio,Along,Rate);
    }
    R.Animate=R.ShowQuantum&&!R.Suspended;''')
    write(f,s)
    f='WayfarerWorldReference.cpp'
    s=read(f)
    a=s.index('        // The analytical shutter uses voyage time.')
    b=s.index('        StarMaterial->SetVectorParameterValue(TEXT("Tide"),Field);',a)
    s=patch(s,s[a:b],'''        const auto& Wave=S.Transit.Passage;
        const float QualityScale=DriftQuality>1?1.f:DriftQuality>0?.7f:0.f;
        const FLinearColor Field(QualityScale*Wave.Coupling,Wave.Distance,Wave.Rate,1.f);
''')
    write(f,s)
    f='WayfarerFlightVisuals.cpp'
    s=read(f)
    weights=next(x for x in s.splitlines() if x.startswith('    const float Weights[]={State.Ring,'))
    s=patch(s,weights,'''    // W01 paints the field at celestial depth. Retire the legacy rings, speed
    // lines and flash quads, including when the camera moves outside the ship.
    // Keep the fault cue. The actual abort and its audio are still edge-driven.
    const float Weights[]={0.f,0.f,0.f,0.f,0.f,State.Shot==WFTransitPresentation::ECue::Interrupted?float(State.ShotGain):0.f};''')
    a=s.index('        static constexpr float Profile[2][64]=')
    b=s.index('        for(int32 I=0;I<FieldReturns.Num();I++){',a)
    s=patch(s,s[a:b],'''        const auto& Passage=S0.Transit.Passage;
        const float Incident=(Powered&&!R.VesselPlayerRoot.IsValid())?2.f*Gain*Passage.Coupling:0.f;
''')
    a=s.index('                const float Flux=FMath::Lerp(Profile[I]')
    b=s.index('            }\n            if(L->IsVisible()!=(Incident>',a)
    s=patch(s,s[a:b],'''                // Integrate the same travel coordinate at the two windshield
                // reveals. Table is authored from the scattering texture.
                const float Segment=Passage.Distance*64.f;
                const int32 SampleIndex=FMath::FloorToInt(Segment);
                '''+unit('sail_flux.inl')+'''
                const float Energy=FMath::Lerp(SailFlux[I&1][SampleIndex&63],SailFlux[I&1][(SampleIndex+1)&63],Segment-SampleIndex);
                L->SetIntensity((242.f+311.f*Passage.Rate)*Energy*Incident);
''')
    write(f,s)
    f='WayfarerGameRuntime.cpp'
    s=read(f)
    a=s.index('            X.QPos=Exit?')
    b=s.index('            X.Turbine=',a)
    s=patch(s,s[a:b],'''            X.QPos=Motion.Passage.Distance;
            X.Flow=Motion.Passage.Field;
            X.Ramp=Motion.Passage.Hum;
''')
    write(f,s)
