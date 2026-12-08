// Inserted only in the isolated review build, after the case is assembled.
if (Case.Code == TEXT("BuckleReview") && Prefix == TEXT("CasePrototypes/supplies_S1_secured/"))
{
    TArray<USceneComponent*> CaseChildren;
    Parent->GetChildrenComponents(false, CaseChildren);
    TArray<UStaticMeshComponent*> Straps;
    UMaterialInterface* Steel = nullptr;
    UMaterialInterface* Plate = nullptr;
    for (USceneComponent* Child : CaseChildren)
    {
        auto* Part = Cast<UStaticMeshComponent>(Child);
        if (!Part || !Part->GetStaticMesh()) continue;
        auto* Material = Part->GetMaterial(0);
        if (!Material) continue;
        if (Material == SecuredStrapMaterial) Straps.Add(Part);
        if (Material->GetName() == TEXT("MI_cmat_0000")) Steel = Material;
        if (Material->GetName() == TEXT("MI_cmat_0001")) Plate = Material;
    }
    auto* Sample = LoadObject<UStaticMesh>(nullptr,TEXT("/Game/K01CargoBuckle/SM_CargoS1_StrapTensioner_Sample.SM_CargoS1_StrapTensioner_Sample"));
    if (Sample && Steel && Plate && Straps.Num() == 6)
    {
        auto* Part = Straps.Pop();
        Part->SetStaticMesh(Sample);
        Part->SetRelativeTransform(FTransform::Identity);
        Part->SetMaterial(0, SecuredStrapMaterial);
        Part->SetMaterial(1, Steel);
        Part->SetMaterial(2, Plate);
        Part->ComponentTags.Add(TEXT("BuckleReview"));
        for (auto* Old : Straps) Old->DestroyComponent();
    }
}
