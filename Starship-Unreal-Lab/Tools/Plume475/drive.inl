// Keep K01 core illumination separate from C03's shared hull slot.
void AWayfarerFlightVisuals::ClearDrivePlumes()
{
    for(int I=0;I<CoreOriginals.Num();++I)
        if(IsValid(Cores[I])&&Cores[I]->GetMaterial(0)==CoreMaterials[I])Cores[I]->SetMaterial(0,CoreOriginals[I]);
    for(auto C:PlumeMeshes)if(IsValid(C))C->DestroyComponent();
    PlumeMeshes.Empty();PlumeMaterials.Empty();CoreMaterials.Empty();Cores.Empty();CoreOriginals.Empty();
    for(int I=0;I<2;++I){Output[I]=-1.;CoreGain[I]=-1.;}
}

void AWayfarerFlightVisuals::InitializeDrivePlumes(USceneComponent* VesselRoot)
{
    ClearDrivePlumes();DriveRoot=VesselRoot;SnowowlPlumes=VesselRoot!=nullptr;
    auto* Atlas=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Plume330/M_K01_Exhaust"));
    auto* Cone=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Plume330/SM_GP008_ThrustCone"));
    auto* Plane=LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane"));
    if(!Atlas||!Cone||!Plane)return;
    if(SnowowlPlumes){
        // MAIN473 P10: marker +X is thrust; exhaust is -X. Centimetres, ship local.
        Nozzles[0]=FVector(-1685,-387,79.67);Nozzles[1]=FVector(-1685,387,79.67);
    }else{
        Cores.SetNum(2);
        for(TActorIterator<AActor> It(GetWorld());It;++It){
            const int Side=It->ActorHasTag(TEXT("part_02513"))?0:It->ActorHasTag(TEXT("part_02514"))?1:INDEX_NONE;
            if(Side!=INDEX_NONE)Cores[Side]=It->FindComponentByClass<UStaticMeshComponent>();
        }
        for(auto* Core:{Cores[0].Get(),Cores[1].Get()})if(!Core||!Core->GetMaterial(0))return;
        for(int I=0;I<2;++I){
            auto* Core=Cores[I].Get();const auto Box=Core->Bounds.GetBox();
            Nozzles[I]=FVector(Box.Min.X,Box.GetCenter().Y,Box.GetCenter().Z);
            auto* Original=Core->GetMaterial(0);CoreOriginals.Add(Original);
            CoreEmission[I]=FLinearColor::Black;CoreTint[I]=FLinearColor::White;
            Original->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Emission")),CoreEmission[I]);
            Original->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),CoreTint[I]);
            CoreMaterials.Add(Core->CreateDynamicMaterialInstance(0,Original));
        }
    }
    for(int I=0;I<2;++I)for(int J=0;J<2;++J){
        auto* C=Part(*this,J==0?Plane:Cone);auto* M=UMaterialInstanceDynamic::Create(Atlas,this);
        M->SetScalarParameterValue(TEXT("Card"),J==0?1.f:0.f);
        C->SetMaterial(0,M);C->SetVisibility(false);PlumeMeshes.Add(C);PlumeMaterials.Add(M);
    }
}

void AWayfarerFlightVisuals::DrivePlumes(FVector Eye,double Clock,double Order,double Port,double Starboard,bool Balanced,USceneComponent* VesselRoot)
{
    if(SnowowlPlumes!=(VesselRoot!=nullptr)||DriveRoot.Get()!=VesselRoot)InitializeDrivePlumes(VesselRoot);
    if(PlumeMeshes.Num()!=4)return;
    const auto Frame=VesselRoot?VesselRoot->GetComponentTransform():FTransform::Identity;
    const FVector Aft=Frame.TransformVectorNoScale(FVector(-1,0,0));
    const float AtlasFrame=static_cast<int>(FMath::FloorToDouble(FMath::Fmod(Clock,.8)*20.))%16;
    for(int I=0;I<2;++I){
        const double Capacity=I?Starboard:Port;
        const double O=FMath::Clamp(Order*(Balanced?FMath::Min(Port,Starboard):Capacity),0.,1.);
        const double Gain=Capacity>0?.15+.85*O:0.;
        if(CoreMaterials.IsValidIndex(I)&&Gain!=CoreGain[I]){
            CoreMaterials[I]->SetVectorParameterValue(TEXT("Emission"),CoreEmission[I]*Gain);
            CoreMaterials[I]->SetVectorParameterValue(TEXT("Tint"),CoreTint[I]*(Capacity>0?1.:.1));CoreGain[I]=Gain;
        }
        const bool Visible=O>.0001&&Quality>0;
        auto* Card=PlumeMeshes[I*2].Get();auto* Cone=PlumeMeshes[I*2+1].Get();
        if(Visible!=Card->IsVisible()){Card->SetVisibility(Visible);Cone->SetVisibility(Visible);}
        if(!Visible){Output[I]=O;continue;}
        const FVector Origin=Frame.TransformPosition(Nozzles[I])+Aft*1.5;
        const FVector Look=(Eye-Origin).GetSafeNormal();
        FVector Width=FVector::CrossProduct(Look,Aft).GetSafeNormal();
        if(Width.IsNearlyZero())Width=Frame.GetUnitAxis(EAxis::Z);
        const double L=.45+.55*O,W=.8+.2*O,S=SnowowlPlumes?112./62.:1.742;
        const double Length=(SnowowlPlumes?300.*S:523.)*L;
        Card->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXY(Aft,Width).ToQuat(),Origin+Aft*(.5-.09)*Length,FVector(Length/100.,(SnowowlPlumes?1.1*S:1.92)*W,1.)));
        // Berth rebasing can move the root while output stays constant.
        Cone->SetWorldTransform(FTransform(Frame.GetRotation()*FRotator(0,180,0).Quaternion(),Origin,FVector(S*L,S*W,S*W)));
        if(O!=Output[I])for(int J=0;J<2;++J)PlumeMaterials[I*2+J]->SetScalarParameterValue(TEXT("Intensity"),3.5*O);
        for(int J=0;J<2;++J)PlumeMaterials[I*2+J]->SetScalarParameterValue(TEXT("Frame"),AtlasFrame);
        Output[I]=O;
    }
}
