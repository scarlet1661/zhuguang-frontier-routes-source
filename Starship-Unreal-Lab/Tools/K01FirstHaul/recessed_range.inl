// Spill from the two aperture lenses. Bulbs, shutters and door light
// already share this corner; do not leave free-standing approach beams.
static void guideWash(AWayfarerWorld& Owner,USceneComponent* Room,int Side){
    const V3 Emitter(5102.,1464.*Side,1495.);
    const V3 Socket=V3(Side<0?7170.:7820.,0.,230.);
    auto* Glow=NewObject<USpotLightComponent>(&Owner);
    Owner.AddInstanceComponent(Glow);
    Glow->SetupAttachment(Room);Glow->SetMobility(EComponentMobility::Movable);
    Glow->SetRelativeLocationAndRotation(Emitter,(Socket-Emitter).Rotation());
    Glow->SetUseInverseSquaredFalloff(true);Glow->SetIntensityUnits(ELightUnits::Candelas);
    Glow->SetIntensity(Side<0?987.f:1317.f);
    Glow->SetLightColor(Side<0?FLinearColor(.66f,.862f,1.f):FLinearColor(1.f,.861f,.663f));
    Glow->SetSourceLength(114);Glow->SetSourceRadius(7);
    Glow->SetInnerConeAngle(11);Glow->SetOuterConeAngle(30);
    Glow->SetAttenuationRadius(4850);Glow->SetCastShadows(true);
    Glow->ComponentTags.Add(TEXT("FreightSweep"));Glow->RegisterComponent();
}
