{
    struct FPanel { const TCHAR* Name; int Index; FLinearColor Color; };
    struct FDrawing { const TCHAR* OwnerId; const TCHAR* MeshAsset; int Slots; FLinearColor Origin; TArray<FPanel> Areas; };
    const FDrawing Drawings[]={
// generated slots
    };
    UMaterialInterface* FinishHouse=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulCarrier/M_Carrier.M_Carrier"));
    if (!FinishHouse) return false;
    struct FJob { UStaticMeshComponent* Piece; int Index; UMaterialInstanceDynamic* Coat; };
    TArray<FJob> PaintQueue;
    for(const FDrawing& Rail:Drawings) {
        auto* VesselOwner=Actors.FindRef(Rail.OwnerId);
        if(!VesselOwner||DuplicateIds.Contains(Rail.OwnerId))return false;
        TInlineComponentArray<UStaticMeshComponent*> RigidParts(VesselOwner);
        UStaticMeshComponent* Body=nullptr;
        for(auto* Candidate:RigidParts){
            if(Candidate->GetStaticMesh()&&Candidate->GetStaticMesh()->GetPathName()==Rail.MeshAsset) {
                if(Body)return false;
                Body=Candidate;
            }
        }
        if(!Body||Body->GetNumMaterials()!=Rail.Slots)return false;
        const TArray<FStaticMaterial>& Sections=Body->GetStaticMesh()->GetStaticMaterials();
        TSet<int32> Used;
        for(const FPanel& Tag:Rail.Areas){
            // The importer may reorder slots. Use their names where possible,
            // and only use manifest ordering for stripped slot names.
            int Found=Body->GetMaterialIndex(FName(Tag.Name));
            if(Found==INDEX_NONE) {
                const auto& Slot=Sections[Tag.Index].MaterialSlotName;
                if(!Slot.IsNone()&&!Slot.ToString().EndsWith(Tag.Name))return false;
                Found=Tag.Index;
            }
            if(Used.Contains(Found))return false;
            Used.Add(Found);
            UMaterialInstanceDynamic* Coat=UMaterialInstanceDynamic::Create(FinishHouse,Body);
            if(!Coat)return false;
            Coat->SetVectorParameterValue(TEXT("DrawingOrigin"),Rail.Origin);
            Coat->SetVectorParameterValue(TEXT("Prime"),Tag.Color);
            Coat->SetScalarParameterValue(TEXT("Sheen"),Tag.Color.A);
            PaintQueue.Add(FJob{Body,Found,Coat});
        }
    }
    for(const FJob& Job:PaintQueue)Job.Piece->SetMaterial(Job.Index,Job.Coat);
}
