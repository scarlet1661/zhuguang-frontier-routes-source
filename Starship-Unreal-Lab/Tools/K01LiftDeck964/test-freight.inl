    if(Bay.Units==8 && FParse::Param(FCommandLine::Get(),TEXT("WayfarerPackageAudit")) &&
       FCString::Strstr(FCommandLine::Get(),TEXT("wide-"))){
        FBox Outline(ForceInit);
        TArray<USceneComponent*> FreightChildren;
        Root->GetChildrenComponents(true,FreightChildren);
        for(auto* Child:FreightChildren){
            auto* Mesh=Cast<UStaticMeshComponent>(Child);
            if(!Mesh || !Mesh->GetStaticMesh() || Mesh->ComponentHasTag(TEXT("CargoCollision")) ||
               Mesh->ComponentHasTag(TEXT("CargoLabelGraphic")))continue;
            const auto Relative=Mesh->GetComponentTransform().GetRelativeTransform(Root->GetComponentTransform());
            Outline+=Mesh->GetStaticMesh()->GetBoundingBox().TransformBy(Relative);
        }
        const auto Size=Outline.GetSize();
        check(Size.X>0 && Size.Y>0);
        Root->SetRelativeScale3D(FVector(190./Size.X,164./Size.Y,1.));
        Box->SetRelativeLocation(Outline.GetCenter());
        Box->SetBoxExtent(Outline.GetExtent());
        Box->ComponentTags.Add(TEXT("WideFreight964"));
    }
