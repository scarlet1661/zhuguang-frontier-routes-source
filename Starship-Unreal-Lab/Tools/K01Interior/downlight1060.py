"""Seat the Shipping downlight in its recessed optic. Only the matching mounted cabin opts in."""
def stage(source):
    path = source / "WayfarerKestrelHelm.cpp"
    data = path.read_text(encoding="utf8")
    def insert(mark, block):
        nonlocal data
        assert data.count(mark) == 1, mark
        data = data.replace(mark, block + "\n" + mark)
    insert('#include "Components/PointLightComponent.h"', '#include "Components/SpotLightComponent.h"')
    insert('        if(Status.Id.StartsWith(TEXT("H08")))MountNewCupboards();', '''
        UPointLightComponent* ImportedDownlight=nullptr;
        UMaterialInterface* Diffuser=nullptr;
        int32 LensModule=INDEX_NONE, LensSlot=INDEX_NONE;
        if(Plan->HasField(TEXT("recessedDownlight"))){
            for(int32 I=0;I<Modules.Num();++I){
                if(S(Modules[I]->AsObject(),"name")!=TEXT("Downlight"))continue;
                for(int32 J=0;J<Meshes[I]->GetStaticMaterials().Num();++J){
                    const auto* M=Meshes[I]->GetMaterial(J);
                    if(M && M->GetFName()==TEXT("MI_Mould1038")){LensModule=I; LensSlot=J; break;}
                }
            }
            for(TActorIterator<AActor> It(GetWorld());It;++It){
                if(!It->ActorHasTag(TEXT("light_part_01384")))continue;
                ImportedDownlight=It->FindComponentByClass<UPointLightComponent>();
                break;
            }
            Diffuser=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/K01HabitatNative/MI_Frost1037.MI_Frost1037"));
            if(!ImportedDownlight || !Diffuser || LensSlot==INDEX_NONE){
                Status.MissingAssets.Add(TEXT("01384:lamp_or_diffuser"));
                InteriorPacks.Add(MoveTemp(Status));
                continue;
            }
        }''')
    insert('                const int32 OriginalSlot=OriginalTableSlot(S(D,"name"));','                if(I==LensModule)C->SetMaterial(LensSlot,Diffuser);')
    insert('        MountBoxes(A(Plan,"solidEquipment"));','''
        if(ImportedDownlight){
            auto* Beam=NewObject<USpotLightComponent>(this,TEXT("HabRecessedDownlight"));
            AddInstanceComponent(Beam);
            Beam->SetMobility(EComponentMobility::Movable);
            Beam->SetupAttachment(Rack);
            Beam->SetRelativeLocation(FVector(100,-140,252.36));
            Beam->SetRelativeRotation(FVector::DownVector.Rotation());
            Beam->SetIntensityUnits(ELightUnits::Candelas);
            Beam->SetIntensity(1.45f);
            Beam->SetLightColor(ImportedDownlight->GetLightColor());
            Beam->SetAttenuationRadius(ImportedDownlight->AttenuationRadius);
            Beam->SetInnerConeAngle(52.f);
            Beam->SetOuterConeAngle(78.f);
            Beam->SetSourceRadius(3.68f);
            Beam->SetCastShadows(true);
            Beam->RegisterComponent();
            ImportedDownlight->SetVisibility(false);
        }''')
    path.write_text(data,encoding="utf8")
