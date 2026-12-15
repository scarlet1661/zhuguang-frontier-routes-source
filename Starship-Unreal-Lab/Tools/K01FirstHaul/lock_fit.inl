// Shipyard outfitting. The existing collision and dock state are authoritative.
// Clear superseded purely visual strokes, not the floor, shutters or carton racks.
const int stationOffset=Port.Moving-529;
const int zone=stationOffset/726;
auto* slab=CastPart(426+stationOffset);
if(!slab||!ApronStock||!slab->GetNumMaterials())return false;
const auto pose=slab->GetComponentTransform().GetRelativeTransform(Room->GetComponentTransform());
const auto footprint=slab->CalcBounds(pose);
if(!footprint.Origin.Equals({0.,0.,-223.5},2.) ||
   !footprint.BoxExtent.Equals({4800.,2400.,60.},2.))return false;
// Transform the original local vertices, with any scale/permutation, to the
// shipyard coordinate system. The field is invariant to turning the ship.
const V3 u=pose.TransformVector(V3::XAxisVector);
const V3 v=pose.TransformVector(V3::YAxisVector);
const V3 t=pose.TransformVector(V3::ZAxisVector);
const auto ink=[&](V3 K){return FLinearColor(float(K.X),float(K.Y),float(K.Z),1.f);};
auto* Deck=UMaterialInstanceDynamic::Create(ApronStock,&Owner);
Deck->SetVectorParameterValue(TEXT("Along"),ink({u.X,v.X,t.X}));
Deck->SetVectorParameterValue(TEXT("Across"),ink({u.Y,v.Y,t.Y}));
Deck->SetVectorParameterValue(TEXT("From"),ink(pose.GetLocation()));
Deck->SetVectorParameterValue(TEXT("Ochre"),Port.Stripe);
slab->SetMaterial(0,Deck);
slab->ComponentTags.Add(TEXT("FittedPlate"));
auto retire=[&](int part){
    if(auto* b=CastPart(part+stationOffset)){
        b->SetHiddenInGame(true,false);
        b->SetVisibility(false,false);
        b->SetCastShadow(false);
    }
};
for(int part:{323,326,329,332,335,338,341,344,347,348,397,400,403,406,409,412,415,418,421,422,
              444,462,478,496,512})retire(part);
// Redundant baked luminous pillars and ochre rear-door appliques.
for(int part:{560,563,615,618,590,596,606,612})retire(part);
for(int j=722;j<=735;j++)retire(j);
UMaterialInterface* Pal[Count];
for(int k=0;k<Count;k++)Pal[k]=Finish[k];
const bool heat=zone==0,bay=zone==1;
auto gloss=[&](FLinearColor base,float polish,float metal,FLinearColor glow){
    auto* D=Opaque(base,polish,metal);
    D->SetVectorParameterValue(TEXT("Emission"),glow);
    return D;
};
Pal[HardSteel]=Opaque({.057f,.078f,.089f},.455f,.513f);
Pal[Primer]=Opaque(Port.Paint*(heat?.82f:bay?.791f:.752f),.485,.227);
Pal[Mark]=Opaque(Port.Stripe*.884f,.482f,.207f);
Pal[Porcelain]=Opaque({.508f,.482f,.426f},.413f,.239f);
Pal[Glass]=gloss({.018f,.065f,.085f},.163f,.480f,
    heat?FLinearColor(.004f,.018f,.026f):bay?FLinearColor(.004f,.029f,.051f):FLinearColor(.026f,.051f,.023f));
Pal[Lamp]=gloss({.762f,.57f,.27f},.26f,.19f,{3.1f,1.546f,.411f});
Pal[Frost]=gloss({.43f,.64f,.74f},.32f,.11f,
    heat?FLinearColor(1.25f,1.62f,1.56f):bay?FLinearColor(.784f,1.94f,2.19f):FLinearColor(1.492f,1.97f,1.24f));
for(double s:{-1.,1.}){
    Metal Rib;
    SlipHouse fitted(Rib,s,zone);
    fitted.build();
    auto* Skin=Rib.mount(Owner,Room,Room,Pal,TEXT("Slipside"));
    Skin->SetCastShadow(true);
    // Station-owned carrier. It never takes an item from the order queue.
    Metal moving;
    SlipHouse cart(moving,s,zone);
    cart.upperLine();
    auto* Travel=moving.mount(Owner,Room,Room,Pal,TEXT("CeilingRail"));
    Travel->SetCastShadow(true);
    Owner.DockTransit.Add(Travel);
    // Landing-zone protection starts under the toe boards. No new volumes
    // on the playable crossing or under the sliding shutter. Use query only.
    for(int side:{-1,1}){
        auto* Rail=NewObject<UBoxComponent>(&Owner);
        Owner.AddInstanceComponent(Rail);Rail->SetupAttachment(Room);
        Rail->SetMobility(EComponentMobility::Movable);
        Rail->SetRelativeLocation(V3(side*2557.,s*2223.,-18.));
        Rail->SetBoxExtent({2041.,179.,147.});
        Rail->SetGenerateOverlapEvents(false);
        Rail->SetCanEverAffectNavigation(false);
        Rail->SetCollisionObjectType(ECC_WorldStatic);
        Rail->SetCollisionResponseToAllChannels(ECR_Ignore);
        Rail->SetCollisionResponseToChannel(ECC_Pawn,ECR_Block);
        Rail->SetCollisionResponseToChannel(ECC_Camera,ECR_Block);
        Rail->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
        Rail->RegisterComponent();
    }
    // Local light is carried from the actual opal diffusers. Aim is fixed
    // to the pier, so turning the ship doesn't drag the pool of light.
    for(int j:{-7,-3,1,5}){
        const double along=j*533.;
        auto* Flood=NewObject<USpotLightComponent>(&Owner);
        Owner.AddInstanceComponent(Flood);
        Flood->SetMobility(EComponentMobility::Movable);
        Flood->SetupAttachment(Room);
        const V3 L(along,s*1876.,1051.);
        const V3 K(along-362.,s*2051.,93.);
        Flood->SetRelativeLocationAndRotation(L,(K-L).Rotation());
        Flood->SetUseInverseSquaredFalloff(true);
        Flood->SetIntensityUnits(ELightUnits::Candelas);
        Flood->SetSourceRadius(17.f);
        Flood->SetSoftSourceRadius(31.f);
        Flood->SetSourceLength(68.f);
        Flood->SetLightColor(heat?FLinearColor(1.f,.79f,.565f):bay?FLinearColor(.59f,.868f,1.f):FLinearColor(.83f,1.f,.713f));
        Flood->SetIntensity(s<0?576.f:488.f);
        Flood->SetInnerConeAngle(4.f);
        Flood->SetOuterConeAngle(55.f);
        Flood->SetAttenuationRadius(1605.f);
        Flood->SetCastShadows(false);
        Flood->RegisterComponent();
    }
}
