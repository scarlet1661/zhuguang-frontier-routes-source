// Cabin-local momentary switches. The face normals match the physical panel, not the aim vector.
namespace K01Keys
{
    struct FKeySpec {
        const TCHAR* Name;
        FVector Face;
        FVector Normal;
        double Stroke;
        double HalfWidth,HalfHeight;
    };
    const FVector RepeaterAxis(0., -FMath::Cos(.12), FMath::Sin(.12));
    const FKeySpec Keys[]={
        {TEXT("RouteMinus"),FVector(213.8,281.96402,103.96650),RepeaterAxis,.118,1.34,1.058},
        {TEXT("RoutePage"), FVector(217.45,281.96402,103.96650),RepeaterAxis,.118,1.34,1.058},
        {TEXT("RoutePlus"), FVector(221.1,281.96402,103.96650),RepeaterAxis,.118,1.34,1.058},
        {TEXT("BerthMinus"),FVector(110.42,-296.459,105.4),FVector::RightVector,.145,2.715,2.155},
        {TEXT("BerthPlus"), FVector(116.88,-296.459,105.4),FVector::RightVector,.145,2.715,2.155}
    };
    // Full travel after a short push, then slower return under a damped spring.
    float Curve(float Age){
        const float T=FMath::Clamp(Age<.065f?Age/.065f:1.f-(Age-.104f)/.143f,0.f,1.f);
        return T*T*(3.f-2.f*T);
    }
}

void AWayfarerCabinPresentation::BindCabinKey(const FString& Name,UStaticMeshComponent* Component)
{
    for(int32 J=0;J<5;++J)if(Name==K01Keys::Keys[J].Name){
        CabinKeys[J]=Component;
        KeyAge[J]=1.f;
        KeyRest[J]=Component->GetRelativeLocation();
    }
}

FString AWayfarerCabinPresentation::KeyTarget(const FVector& Eye,const FVector& Forward,const AActor* Player) const
{
    if(!MessDatum.IsValid() || (MessGuest.IsValid() && (MessLeaving||MessTravel<.999f)))return FString();
    const auto Basis=MessDatum->GetComponentTransform();
    const FVector O=Basis.InverseTransformPosition(Eye);
    const FVector D=Basis.InverseTransformVectorNoScale(Forward);
    for(int32 I=0;I<5;++I){
        if(!CabinKeys[I].IsValid() || (I<3&&!MessPanel.IsValid()))continue;
        const auto& Key=K01Keys::Keys[I];
        const double F=-D.Dot(Key.Normal);
        if(F<.3)continue;
        const double Depth=(O-Key.Face).Dot(Key.Normal)/F;
        if(Depth<2.||Depth>150.)continue;
        const FVector P=O+D*Depth-Key.Face;
        if(FMath::Abs(P.X)>Key.HalfWidth+.22 || FMath::Abs(P.Dot(FVector(0.,-Key.Normal.Z,Key.Normal.Y)))>Key.HalfHeight+.22)continue;
        FHitResult Hit;
        FCollisionQueryParams Trace(SCENE_QUERY_STAT(K01KeyReach),false,Player);
        if(GetWorld()->LineTraceSingleByChannel(Hit,Eye,Eye+Forward*FMath::Max(0.,Depth-3.),ECC_Visibility,Trace))continue;
        return Key.Name;
    }
    return FString();
}

bool AWayfarerCabinPresentation::PressCabinKey(const FString& Name)
{
    int32 J=0;
    while(J<5&&Name!=K01Keys::Keys[J].Name)++J;
    if(J>=5)return false;
    if(!CabinKeys[J].IsValid()||KeyAge[J]<.105f)return true;
    if(J<3){
        // Key and wheel share the same detent, pointer and display redraw.
        const FVector Into=-K01Keys::RepeaterAxis;
        const FVector Up(0,-Into.Z,Into.Y);
        const FVector Axis=FVector(242,286.6604227,125.0055868)-3.33*Into-21.45*Up+FVector(J==1?15.5:26.9,0,0);
        if(AdjustMessWheel(Axis-Into*5.,Into,J?1:-1)<0)return false;
    }else{
        if(!ReadingSource.IsValid()){
            const auto Local=MessDatum->GetComponentTransform();
            double Best=36.;
            for(auto& Candidate:Lights)if(auto* C=Candidate.Get()){
                const double Radius=FVector::Dist(Local.InverseTransformPosition(C->GetComponentLocation()),FVector(113.65,-293.,127.));
                if(Radius<Best && C->Intensity>0.f){
                    Best=Radius;
                    ReadingSource=C;
                    ReadingRated=C->Intensity;
                }
            }
        }
        if(!ReadingSource.IsValid())return false;
        ReadingLevel=FMath::Clamp(ReadingLevel+(J==4?1:-1),0,4);
    }
    KeyAge[J]=0.f;
    return true;
}

int32 AWayfarerCabinPresentation::MessReadback() const
{
    return MessPanel.IsValid()?MessPanel->Page*10+MessPanel->Level:-1;
}
double AWayfarerCabinPresentation::KeyReadback(int32 J) const
{
    return J>=0&&J<5&&CabinKeys[J].IsValid()?10.*FVector::Dist(CabinKeys[J]->GetRelativeLocation(),KeyRest[J]):-1.;
}

void AWayfarerCabinPresentation::AdvanceCabinKeys(float Dt)
{
    if(Dt<=0.f)return;
    for(int32 J=0;J<5;++J)if(KeyAge[J]<.247f && CabinKeys[J].IsValid()){
        KeyAge[J]=FMath::Min(.247f,KeyAge[J]+Dt);
        const auto& K=K01Keys::Keys[J];
        const double Push=KeyAge[J]>=.247f?0.:K.Stroke*K01Keys::Curve(KeyAge[J]);
        CabinKeys[J]->SetRelativeLocation(KeyRest[J]-K.Normal*Push);
    }
    if(ReadingSource.IsValid()){
        const float Levels[]={.06f,.18f,.39f,.67f,1.f};
        const float Target=Levels[ReadingLevel];
        if(!FMath::IsNearlyEqual(Target,ReadingGain)){
            ReadingGain+= (Target-ReadingGain)*(1.f-FMath::Exp(-Dt*21.f));
            if(FMath::Abs(Target-ReadingGain)<.001f)ReadingGain=Target;
            ReadingSource->SetIntensity(ReadingRated*ReadingGain);
        }
    }
}
