"""Passing matter gets a hull-frame velocity and lights the two window reveals.
The star catalogue itself never participates in the flow."""
def install(read,write,unit,patch,version):
    f='WayfarerWorldReference.h'
    write(f,patch(read(f),'float DeepSpaceStarGain=0.f;',
              'float DeepSpaceStarGain=0.f;\n    int32 DriftQuality=2;'))
    f='WayfarerWorldReference.cpp'
    s=patch(read(f),'DeepSpaceStarGain=StarMaterial->', '''GConfig->GetInt(TEXT("WayfarerFlightVisuals"),TEXT("Quality"),DriftQuality,GGameIni);
            DeepSpaceStarGain=StarMaterial->''')
    s=patch(s,'SceneAttitude=Attitude;', '''if(StarMaterial){
        // The analytical shutter uses voyage time. Turning the head, reopening
        // a panel and restarting a saved flight never reset the population.
        const auto& T=S.Transit;
        FLinearColor Field=FLinearColor::Black;
        if(DriftQuality>0 && T.ShowQuantum && T.Phase==TEXT("cruise") && T.QuantumPhase==T.Phase){
            const double t=FMath::Clamp(T.PhaseProgress,0.,1.);
            const double U=t*t*t*(10.+t*(-15.+6.*t));
            const double V=16.*t*t*(1.-t)*(1.-t);
            const double exposure=FMath::SmoothStep(0.,.076,t)*FMath::SmoothStep(0.,.105,1.-t);
            const double density=DriftQuality>1?1.:.66;
            Field=FLinearColor(density*exposure*(.56+.61*V),(.24*t+.76*U)*T.PhaseDurationSeconds,V,1.);
        }
        StarMaterial->SetVectorParameterValue(TEXT("Tide"),Field);
    }
    SceneAttitude=Attitude;''')
    write(f,s)
    f='WayfarerFlightVisuals.cpp'
    s=patch(read(f),'L->SetIntensity(224.f*Flux*Incident);','''const auto& Q=S0.Transit;
                const double u=Q.Phase==TEXT("cruise")?FMath::Clamp(Q.PhaseProgress,0.,1.):0.;
                const float scatter=16.*u*u*(1.-u)*(1.-u);
                // Keep the ship's body reflectance. Only incident light changes.
                L->SetIntensity((224.f+338.f*scatter)*(.63f*Flux+.37f)*Incident);''')
    write(f,s)
