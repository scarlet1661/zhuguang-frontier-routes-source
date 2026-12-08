namespace FootA3
{
// Mesh origins are the physical pivots, in K-01 ship centimetres.
enum EPart { Fixed, Pad, Pin, FrontLink, RearLink, Cylinder, Rod, Count };
constexpr const TCHAR* Names[] = {TEXT("Fixed"),TEXT("Pad"),TEXT("Pin"),TEXT("Link405"),
    TEXT("Link459"),TEXT("Cylinder"),TEXT("Rod")};
const FVector Home[] = {{445,180,-163.5},{445,180,-163.5},{445,180,-163.5},{405,180,-87},
    {459,180,-87},{382,180,-94},{415.05,180,-123.515}};
struct FFinish { const TCHAR* Slot; FLinearColor Tint; float Rough, Metal; };
const FFinish Finishes[] = { /* A3 authored finishes */ };

void Install(AWayfarerMechanisms* Ship, TMap<FString,USceneComponent*>& Nodes,
             const TMap<FString,AActor*>& Actors)
{
    const FString Prefix=TEXT("/Game/K01ForeFoot899/Meshes/SM_K01_A3_");
    if (!FPackageName::DoesPackageExist(Prefix+Names[Fixed])) return;
    UStaticMesh* Meshes[Count]{};
    for (int I=0;I<Count;++I) {
        Meshes[I]=LoadObject<UStaticMesh>(nullptr,*(Prefix+Names[I]));
        if (!ensureMsgf(Meshes[I],TEXT("Missing A3 rigid group %s"),Names[I])) return;
    }
    // Six original display actors of this leg. The remaining three legs and all
    // original landing-door actors keep the normal binding and animation.
    for (int I=2214;I<=2219;++I) {
        AActor* const* Old=Actors.Find(FString::Printf(TEXT("part_%05d"),I));
        if (!ensure(Old && Cast<UStaticMeshComponent>((*Old)->GetRootComponent()))) return;
    }
    TMap<FName,UMaterialInstanceDynamic*> Shared;
    for (int I=0;I<Count;++I) {
        const FString Id=FString(TEXT("A3Foot"))+Names[I];
        auto* C=NewObject<UStaticMeshComponent>(Ship,FName(*Id));
        Ship->AddInstanceComponent(C);
        C->SetMobility(EComponentMobility::Movable);
        C->SetupAttachment(Ship->GetRootComponent());
        C->SetRelativeLocation(Home[I]);
        C->SetStaticMesh(Meshes[I]);
        C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        for (int K=0;K<Meshes[I]->GetStaticMaterials().Num();++K) {
            const FName Slot=Meshes[I]->GetStaticMaterials()[K].MaterialSlotName;
            auto*& M=Shared.FindOrAdd(Slot);
            if (!M) {
                for (const auto& F:Finishes) if (Slot==FName(F.Slot)) {
                    M=UMaterialInstanceDynamic::Create(C->GetMaterial(K),Ship);
                    M->SetVectorParameterValue(TEXT("Tint"),F.Tint);
                    M->SetScalarParameterValue(TEXT("Roughness"),F.Rough);
                    M->SetScalarParameterValue(TEXT("Metallic"),F.Metal);
                    break;
                }
            }
            if (ensure(M)) C->SetMaterial(K,M);
        }
        C->RegisterComponent();
        Nodes.Add(Id,C);
    }
    for (int I=2214;I<=2219;++I)
        Actors[FString::Printf(TEXT("part_%05d"),I)]->GetRootComponent()->SetVisibility(false);
}

void Pose(const TMap<FString,USceneComponent*>& Nodes,float Landing)
{
    auto* const* Present=Nodes.Find(TEXT("A3FootFixed"));
    if (!Present) return;
    const double Travel=1.-Landing;
    auto SmoothStep=[](double V){V=FMath::Clamp(V,0.,1.);return V*V*(3.-2.*V);};
    const double Release=SmoothStep(Travel/.24),Fold=SmoothStep((Travel-.30)/.70);
    const double Start=FMath::Atan2(-54.5,15.),End=FMath::DegreesToRadians(-17.);
    const double A=FMath::Lerp(Start,End,Fold), L=FMath::Sqrt(54.5*54.5+225.);
    const FVector Delta(L*FMath::Cos(A)-15.,0.,L*FMath::Sin(A)+54.5);
    const FVector Eye=Home[Rod]+Delta*.67;
    auto Elev=[](FVector Axis){return FMath::Atan2(Axis.Z,Axis.X);};
    const FRotator ArmPitch(FMath::RadiansToDegrees(A-Start),0,0);
    const FRotator RamPitch(FMath::RadiansToDegrees(Elev(Eye-Home[Cylinder])-Elev(Home[Rod]-Home[Cylinder])),0,0);
    Nodes[TEXT("A3FootPin")]->SetRelativeLocation(Home[Pin]+FVector(0.,14.3*Release,0.));
    Nodes[TEXT("A3FootLink405")]->SetRelativeRotation(ArmPitch);
    Nodes[TEXT("A3FootLink459")]->SetRelativeRotation(ArmPitch);
    Nodes[TEXT("A3FootPad")]->SetRelativeLocation(Home[Pad]+Delta);
    Nodes[TEXT("A3FootCylinder")]->SetRelativeRotation(RamPitch);
    Nodes[TEXT("A3FootRod")]->SetRelativeLocationAndRotation(Eye,RamPitch);
}
}
