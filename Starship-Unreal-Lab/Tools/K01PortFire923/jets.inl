// The locations and outward axes below are generated from the mounted nozzle mesh witnesses.
void AWayfarerFlightVisuals::ManeuverJets(FVector Eye, double Clock, FVector2f Order,bool Prepare)
{
    struct FOutlet { const TCHAR* Name; FVector Exit; FVector Axis; };
    static const FOutlet Outlets[] = {
        @OUTLETS@
    };
    if (ManeuverMeshes.IsEmpty()) {
        if (!Prepare || Quality == 0) return;
        auto* Atlas = LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Plume330/M_K01_Exhaust"));
        auto* Cone = LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Plume330/SM_GP008_ThrustCone"));
        auto* Plane = LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Plane.Plane"));
        if (!Atlas || !Plane || !Cone) return;
        for (const FOutlet& Port : Outlets) {
            for (int Layer=0; Layer<2; ++Layer) {
                auto* C = Part(*this,Layer ? Cone : Plane);
                auto* M = UMaterialInstanceDynamic::Create(Atlas,this);
                M->SetScalarParameterValue(TEXT("Card"),Layer ? 0.f : 1.f);
                M->SetScalarParameterValue(TEXT("Intensity"),4.5f);
                C->SetMaterial(0,M);
                C->ComponentTags.Add(FName(Port.Name));
                C->ComponentTags.Add(Layer ? TEXT("ManeuverCone") : TEXT("ManeuverCard"));
                C->SetVisibility(false);
                ManeuverMeshes.Add(C);
            }
        }
    }
    const int Frame = FMath::FloorToInt(Clock*20.)%16;
    for (int I=0; I<UE_ARRAY_COUNT(Outlets); ++I) {
        const auto& Port = Outlets[I];
        const FVector Axis = Port.Axis;
        const bool Firing = Quality>0 && Axis.Y*Order.X+Axis.Z*Order.Y < -.0001;
        auto* Card = ManeuverMeshes[2*I].Get();
        auto* Cone = ManeuverMeshes[2*I+1].Get();
        if (Card->GetVisibleFlag()!=Firing) { Card->SetVisibility(Firing); Cone->SetVisibility(Firing); }
        if (!Firing) continue;
        const FVector Root = Port.Exit + Axis*1.5;
        FVector Width = FVector::CrossProduct(Eye-Root,Axis).GetSafeNormal();
        if (Width.IsNearlyZero()) Width=FVector::ForwardVector;
        constexpr double Length=224.;
        Card->SetWorldTransform(FTransform(FRotationMatrix::MakeFromXY(Axis,Width).ToQuat(),
            Root+Axis*(.41*Length),FVector(Length/100.,.64,1.)));
        Cone->SetWorldTransform(FTransform(FRotationMatrix::MakeFromX(Axis).ToQuat(),
            Root,FVector(Length/300.,.40,.40)));
        for (auto* Component : {Card,Cone})
            CastChecked<UMaterialInstanceDynamic>(Component->GetMaterial(0))->SetScalarParameterValue(TEXT("Frame"),Frame);
    }
}
