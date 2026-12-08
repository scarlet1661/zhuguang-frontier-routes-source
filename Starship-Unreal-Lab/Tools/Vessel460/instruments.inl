
bool AWayfarerCabinPresentation::InitializeVesselInstruments(const Map& Bindings)
{
    if(Ready)return VesselInstruments;
    if(!Bindings||S(Bindings,"schema")!=TEXT("vessel-instruments/1")||A(Bindings,"screens").Num()!=3)return false;
    TSet<FString> Keys;
    for(auto Value:A(Bindings,"screens")){
        if(Value->Type!=EJson::Object)return false;const auto D=Value->AsObject();const auto Key=S(D,"key");
        if(!In(Key,{"instrument0","instrument1","instrument2"})||Keys.Contains(Key))return false;
        for(const char* Name:{"position","normal","up"}){
            const auto L=A(D,Name);if(L.Num()!=3)return false;
            for(auto V0:L)if(V0->Type!=EJson::Number||!FMath::IsFinite(V0->AsNumber()))return false;
        }
        const auto Normal=Vec(A(D,"normal")),Up=Vec(A(D,"up"));
        if(!FMath::IsNearlyEqual(Normal.SizeSquared(),1.,.0001)||!FMath::IsNearlyEqual(Up.SizeSquared(),1.,.0001)||FMath::Abs(FVector::DotProduct(Normal,Up))>.0001)return false;
        if(N(D,"width")<=0||N(D,"height")<=0||!FMath::IsNearlyEqual(N(D,"width"),2*N(D,"height"),.001))return false;
        Keys.Add(Key);
    }
    Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));if(!Font)return false;
    for(auto Value:A(Bindings,"screens")){
        const auto D=Value->AsObject();const auto Key=S(D,"key");
        auto Mount=NewObject<USceneComponent>(this,*Key);AddInstanceComponent(Mount);Mount->SetupAttachment(RootComponent);Mount->SetMobility(EComponentMobility::Movable);
        Mount->SetRelativeLocation(Vec(A(D,"position")));Mount->SetRelativeRotation(FRotationMatrix::MakeFromXZ(Vec(A(D,"normal")),Vec(A(D,"up"))).ToQuat());Mount->RegisterComponent();Nodes.Add(Key,Mount);
        FTextSurface Surface;Surface.Data=D;
        if(!IsRunningCommandlet()){
            auto W=NewObject<UWidgetComponent>(this);AddInstanceComponent(W);W->SetupAttachment(Mount);W->SetMobility(EComponentMobility::Movable);
            W->SetWidgetSpace(EWidgetSpace::World);W->SetManuallyRedraw(true);W->SetBlendMode(EWidgetBlendMode::Masked);W->SetTwoSided(false);
            W->SetPivot(FVector2D(.5,.5));W->SetDrawSize(FVector2D(1024,512));W->SetBackgroundColor(FLinearColor(FColor::FromHex(TEXT("08141A"))));
            W->SetCollisionEnabled(ECollisionEnabled::NoCollision);W->SetGenerateOverlapEvents(false);W->SetCastShadow(false);W->SetCanEverAffectNavigation(false);
            W->SetRelativeScale3D(FVector(N(D,"width")/1024));W->RegisterComponent();Surface.Widget=W;
        }
        Texts.Add(Key,Surface);
    }
    VesselInstruments=true;Ready=true;return true;
}
