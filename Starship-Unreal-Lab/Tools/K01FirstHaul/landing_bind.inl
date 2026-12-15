// Invisible analytical contact proxies follow the same metre datums as
// ScaleHouse and Daybreak. No blocking volumes on the moving truck or ship.
static UBoxComponent* landsideBody(AWayfarerWorld& Owner,USceneComponent* Room,V3 datum,V3 extent,const FQuat& orientation=FQuat::Identity){
    auto* Shape=NewObject<UBoxComponent>(&Owner);
    Owner.AddInstanceComponent(Shape);
    Shape->SetupAttachment(Room);
    Shape->SetMobility(EComponentMobility::Movable);
    Shape->SetRelativeLocationAndRotation(datum*100.,orientation);
    Shape->SetBoxExtent(extent*100.);
    Shape->SetGenerateOverlapEvents(false);Shape->SetCanEverAffectNavigation(false);
    Shape->SetCollisionObjectType(ECC_WorldStatic);
    Shape->SetCollisionResponseToAllChannels(ECR_Ignore);
    Shape->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
    Shape->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
    Shape->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
    Shape->RegisterComponent();
    return Shape;
}
static void houseLamp(AWayfarerWorld& Owner,USceneComponent* Room,V3 Point,V3 Target,double cd,double radius,bool warmer=false){
    auto* WashLight=NewObject<USpotLightComponent>(&Owner);
    Owner.AddInstanceComponent(WashLight);WashLight->SetupAttachment(Room);
    WashLight->SetMobility(EComponentMobility::Movable);
    WashLight->SetRelativeLocationAndRotation(Point*100.,(Target-Point).Rotation());
    WashLight->SetIntensityUnits(ELightUnits::Candelas);
    WashLight->SetUseInverseSquaredFalloff(true);
    WashLight->SetLightColor(warmer?FLinearColor(1.f,.793f,.514f):FLinearColor(.701f,.899f,1.f));
    WashLight->SetSourceRadius(14.f);WashLight->SetSourceLength(76.f);
    WashLight->SetInnerConeAngle(28);WashLight->SetOuterConeAngle(61);
    WashLight->SetIntensity(float(cd));WashLight->SetAttenuationRadius(float(radius*100.));
    WashLight->SetCastShadows(false);
    WashLight->ComponentTags.Add(TEXT("QuayWorkLight"));
    WashLight->RegisterComponent();
}
static void receivingBeds(AWayfarerWorld& Owner,USceneComponent* Room,Metal& M){
    ScaleHouse Bay(M);Bay.depot();
    constexpr double floor=ScaleHouse::BaseZ;
    for(double h:{-1.,1.}){
        landsideBody(Owner,Room,{1.85*h,20.4,floor+.16},{.667,3.72,.16});
        landsideBody(Owner,Room,{1.85*h,27.38,floor+.16},{.664,2.88,.16});
        landsideBody(Owner,Room,{3.353*h,19.058,floor+.5},{.08,2.69,.5});
        landsideBody(Owner,Room,{2.971*h,17.93,floor+1.42},{.109,.235,1.42});
    }
    houseLamp(Owner,Room,{0.,27.5,4.29},{0.,27.5,floor},224.,8.2);
    houseLamp(Owner,Room,{0.,23.09,2.93},{0.,17.5,floor},318.,10.85,true);
}
