// Optional observation only. Bound intersections are candidates, not hits.
if(Op==TEXT("state") && Arg==TEXT("overhead")){
    WFData::List Lines;
    for(const auto Pixel:{FVector2D(1032,151),FVector2D(945,139),FVector2D(1150,161),FVector2D(1085,118)}){
        FVector Ray,Dir;
        if(!PC->DeprojectScreenPositionToWorld(float(Pixel.X),float(Pixel.Y),Ray,Dir))continue;
        WFData::List Hits;
        for(TActorIterator<AActor> It(PC->GetWorld());It;++It){
            if(It->IsHidden())continue;
            TInlineComponentArray<UPrimitiveComponent*> Prims;
            It->GetComponents(Prims);
            for(auto* C:Prims){
                if(!C->IsRegistered()||!C->IsVisible()||C->bHiddenInGame)continue;
                const auto Bounds=C->Bounds.GetBox();
                if(!FMath::LineBoxIntersection(Bounds,Ray,Ray+Dir*2900.,Dir*2900.))continue;
                if((Bounds.GetCenter()-Ray).Size()>4000.)continue;
                FString Id=It->GetName();
                for(auto& V:It->Tags)Id+=TEXT("|")+V.ToString();
                for(auto& V:C->ComponentTags)Id+=TEXT("|")+V.ToString();
                Hits.Add(MakeShared<FJsonValueObject>(Make({{"tag",Id},{"comp",C->GetName()},
                  {"center",Vector3(Bounds.GetCenter())},{"extent",Vector3(Bounds.GetExtent())},{"at",Vector3(C->GetComponentLocation())}})));
            }
        }
        if(Lines.IsEmpty())Packet->SetArrayField(TEXT("candidates"),Hits);
        Lines.Add(MakeShared<FJsonValueObject>(Make({{"dir",Vector3(Dir)},{"origin",Vector3(Ray)},{"n",int(Hits.Num())}})));
    }
    Packet->SetArrayField(TEXT("rays"),Lines);
}
