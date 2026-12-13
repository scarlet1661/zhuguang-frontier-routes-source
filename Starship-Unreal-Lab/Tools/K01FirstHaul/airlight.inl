// Reflected radiance across the red falcon windscreen. Sample two large lobes
// in ship space; changing the player's head or view target cannot move them.
{
    double ClearSky=0.;
    if(S0.Valid&&Quality&&!R.VesselPlayerRoot.IsValid()&&!S0.QuantumPassesMatter){
        ClearSky=1.;
        if(!Context.IsEmpty()){
            if(auto* Room=R.Stations->Resolve(TEXT("world/")+Context+TEXT("/FreightHangar"))){
                const FVector Berth=Room->GetComponentTransform().InverseTransformPosition(FVector(826.,0.,152.));
                // Stone walls shield the weather side. Fade over the last
                // fraction of the tunnel as the sill itself crosses the jamb.
                ClearSky=FMath::SmoothStep(3670.,5290.,Berth.X);
            }
        }
    }
    double Sector[2]={0.,0.};
    if(ClearSky>.0001){
        const auto Plan=WFWorldReference::Read(S0,R.Game->NavigationRotation(),FVector3d(826.,0.,152.),false);
        if(Plan.Valid&&Plan.Bodies.Num()>0&&Plan.Bodies[0].Visible&&Plan.Bodies[0].AngularRadius>.006){
            const auto& B=Plan.Bodies[0];
            const double edge=FMath::Cos(B.AngularRadius);
            const double r=FMath::Max(1.e-5,FMath::Sin(B.AngularRadius));
            const double d=FMath::Min(.037,r*r*.75);
            for(int i=0;i<2;++i){
                double sum=0.,area=0.;
                for(int j=0;j<7;++j)for(int k=0;k<9;++k){
                    const double a=.043+.151*k,b=-.127+.171*j;
                    const auto dir=FVector3d(1.,i==0?-a:a,b).GetSafeNormal();
                    const double proj=dir|B.Direction;
                    const double weight=dir.X*dir.X*dir.X*FMath::SmoothStep(-.24,.45,b);
                    area+=weight;
                    if(proj<=edge-d)continue;
                    const double dist=proj-FMath::Sqrt(FMath::Max(0.,proj*proj-B.Gap));
                    const auto N=(dir*dist-B.Direction).GetSafeNormal();
                    const double sun=FMath::Max(0.,N|B.SunDirection);
                    const double crescent=FMath::SmoothStep(-.09,.13,N|B.SunDirection);
                    sum+=weight*FMath::SmoothStep(edge-d,edge+d,proj)*(.018+crescent*(.32+.83*sun));
                }
                Sector[i]=ClearSky*sum/FMath::Max(.1,area);
            }
        }
    }
    if(OrbitReturns.IsEmpty()&&(Sector[0]>.001||Sector[1]>.001)){
        for(double Side:{-1.,1.}){
            auto* Sheet=NewObject<URectLightComponent>(this);
            AddInstanceComponent(Sheet);
            Sheet->SetupAttachment(GetRootComponent());
            Sheet->SetMobility(EComponentMobility::Movable);
            const FVector From(1265.,Side*234.,386.);
            Sheet->SetRelativeLocation(From);
            Sheet->SetRelativeRotation((FVector(826.,0.,146.)-From).Rotation());
            Sheet->SetLightColor(FLinearColor(.43f,.673f,1.f));
            Sheet->SetIntensityUnits(ELightUnits::Candelas);
            Sheet->SetSourceWidth(311.f);Sheet->SetSourceHeight(179.f);
            Sheet->SetAttenuationRadius(914.f);
            Sheet->SetSpecularScale(.37f);
            Sheet->SetIndirectLightingIntensity(0.f);
            Sheet->SetCastShadows(true);
            Sheet->SetVisibility(false);
            Sheet->RegisterComponent();
            OrbitReturns.Add(Sheet);
        }
    }
    for(int i=0;i<OrbitReturns.Num();i++){
        auto* Sheet=OrbitReturns[i].Get();
        bool on=Sector[i]>.001;
        if(on)Sheet->SetIntensity(95.f*Sector[i]);
        if(Sheet->IsVisible()!=on)Sheet->SetVisibility(on);
    }
}
