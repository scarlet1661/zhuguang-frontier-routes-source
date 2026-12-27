// Observer only. Compare the actual meshes, reference frames and finishes, not a slot label.
if(Op==TEXT("state")&&Arg==TEXT("rail351")){
    const auto scope351=FreightLens252;
    auto proof351=Make({{"open",scope351.IsValid()},{"passes",scope351?scope351->Passes351:-1},
        {"code",scope351?scope351->Ready351:-1},{"hardware",WFEconomy::Switchgear(M(St,"economy"))}});
    WFData::List bays351;
    for(const auto& spot351:Cargo.Homes)bays351.Add(MakeShared<FJsonValueArray>(Vector3(spot351)));
    proof351->SetArrayField(TEXT("homes"),bays351);
    UProceduralMeshComponent* real351[3]={};
    FTransform base351;
    FVector points351[3];
    int parts351[3]={};
    auto shape351=[](UProceduralMeshComponent* obj351){
        if(!obj351||!obj351->IsVisible()||obj351->bHiddenInGame||!obj351->GetSceneProxy())return FString();
        uint32 value351=0;
        for(int s351=0;s351<obj351->GetNumSections();++s351){
            auto* plane351=obj351->GetProcMeshSection(s351);
            if(!plane351||!plane351->bSectionVisible||plane351->ProcIndexBuffer.IsEmpty())continue;
            value351=FCrc::MemCrc32(plane351->ProcIndexBuffer.GetData(),plane351->ProcIndexBuffer.Num()*sizeof(uint32),value351);
            for(const auto& v351:plane351->ProcVertexBuffer){
                value351=FCrc::MemCrc32(&v351.Position,sizeof(v351.Position),value351);
                value351=FCrc::MemCrc32(&v351.Normal,sizeof(v351.Normal),value351);
                value351=FCrc::MemCrc32(&v351.UV0,sizeof(v351.UV0),value351);
            }
        }
        return FString::Printf(TEXT("%08x"),value351);
    };
    if(Runtime->Cabin&&Runtime->Cargo&&ZGCartridge::View351(*Runtime->Cabin.Get(),real351,base351,points351,parts351)){
        const auto datum351=Runtime->Cargo->GetActorTransform();
        WFData::List top351;
        WFData::List dry351;
        if(scope351&&scope351->Placed351){
            for(const auto& item351:scope351->TableTrial351)if(item351&&item351->IsVisible()){
                dry351.Add(MakeShared<FJsonValueString>(shape351(item351)));
            }
        }
        proof351->SetArrayField(TEXT("trialLab"),dry351);
        TInlineComponentArray<UProceduralMeshComponent*> set351(Runtime->Cabin.Get());
        for(auto* child351:set351){
            if(!child351||!child351->IsVisible()||child351->bHiddenInGame||!child351->GetNumSections())continue;
            const auto rel351=child351->GetComponentTransform().GetRelativeTransform(base351);
            const auto box351=child351->CalcBounds(rel351).GetBox();
            if(box351.Min.Z<90.||box351.Max.Z>164.||box351.Min.X<-986.||box351.Max.X>-885.)continue;
            bool present351=false;
            bool match351=false;
            if(scope351)for(const auto& row351:scope351->LivePanels)
                if(row351.From.Get()==child351&&row351.Shape&&row351.Shape->IsVisible()){
                    present351=true;
                    match351=shape351(row351.Shape)==shape351(child351)&&
                        row351.Shape->GetComponentTransform().Equals(child351->GetComponentTransform().GetRelativeTransform(datum351),.001);
                }
            top351.Add(MakeShared<FJsonValueObject>(Make({{"mesh",shape351(child351)},{"min",Vector3(box351.Min)},{"max",Vector3(box351.Max)},{"mirrored",present351},{"match",match351}})));
        }
        proof351->SetArrayField(TEXT("top"),top351);
        for(int i351=0;i351<3;++i351){
            auto* realPart351=real351[i351];
            auto* print351=scope351&&scope351->Placed351?scope351->Printed351[i351]:nullptr;
            bool same351=print351&&print351->GetNumSections()==realPart351->GetNumSections();
            if(same351)for(int j351=0;j351<print351->GetNumSections();++j351)
                same351=same351&&print351->GetMaterial(j351)==realPart351->GetMaterial(j351);
            const auto root351=realPart351->GetComponentTransform().GetRelativeTransform(datum351);
            const auto face351=base351.GetRelativeTransform(datum351).TransformPosition(points351[i351]);
            auto sample351=Make({{"part",parts351[i351]},{"pose",Vector3(realPart351->GetRelativeLocation())},
                {"face",Vector3(face351)},{"mesh",shape351(realPart351)},{"print",shape351(print351)},
                {"material",same351},{"aligned",print351&&root351.Equals(print351->GetComponentTransform(),.001)}});
            proof351->SetObjectField(FString::Printf(TEXT("%c"),TCHAR('A'+i351)),sample351);
        }
    }
    Packet->SetObjectField(TEXT("rail351"),proof351);
}
