// The four existing bow lenses are subpixel edge-on. Keep their spill on
// the lip when the other ship enters the shadow of the apron. Hull channel
// only, finite radius, no additional beacon or change to the hail code.
static void BowReturn385(FGlow& G,AActor* Body,float Level){
    auto* F=G.Bow385.Get();
    if(!Body||!G.Housing||!G.Cores[0]||Level<=.001f){
        if(F&&F->IsVisible())F->SetVisibility(false);
        return;
    }
    if(!F){
        F=NewObject<UPointLightComponent>(Body);
        Body->AddInstanceComponent(F);
        F->SetupAttachment(Body->GetRootComponent());
        F->SetMobility(EComponentMobility::Movable);
        F->SetRelativeLocation(FVector(1115.,0.,41.));
        F->SetCastShadows(false);
        F->SetLightingChannels(false,true,false);
        F->SetLightColor(FLinearColor(.66f,.88f,1.f));
        F->SetAttenuationRadius(335.f);
        F->SetSourceRadius(21.f);
        F->SetSoftSourceRadius(45.f);
        F->SetSpecularScale(.12f);
        F->SetUseInverseSquaredFalloff(true);
        F->SetIntensityUnits(ELightUnits::Candelas);
        F->SetIntensity(0.f);
        F->RegisterComponent();
        G.Bow385=F;
    }
    F->SetIntensity(6.8f*Level);
    if(!F->IsVisible())F->SetVisibility(true);
}
