
// Only the private screenshot fixture calls this. Step the actual door motor, including its pawn check.
bool AWayfarerCabinPresentation::InspectGalley(int32 Index,float Fraction)
{
    if(Index<0 || Index>=UE_ARRAY_COUNT(GalleySpec) || Fraction<0.f || Fraction>1.f)return false;
    GalleyHold=true;
    auto& Door=GalleyDoors[Index];
    if(!Door.Hinge.IsValid())return Index>=3 && Fraction==0.f;
    const auto& Spec=GalleySpec[Index];
    const float Target=Fraction*Spec.MaxDegrees;
    if(FMath::IsNearlyEqual(Target,Door.Angle,.001f))return true;
    const bool Opening=Target>Door.Angle;
    if(Door.Open!=Opening){
        if(Door.Angle==0.f||Door.Angle==Spec.MaxDegrees)ToggleGalleyDoor(Spec.Action);
        else Door.Open=Opening;
    }
    float Previous[6];
    for(int J=0;J<6;++J)Previous[J]=GalleyDoors[J].Angle;
    for(int N=0;N<100 && FMath::Abs(Target-Door.Angle)>.001f;++N){
        const float Before=Door.Angle;
        AdvanceGalleyDoors(FMath::Min(1.f/60.f,FMath::Abs(Target-Before)/105.f));
        if(Opening ? Door.Angle<=Before : Door.Angle>=Before)return false;
        for(int J=0;J<6;++J)if(J!=Index && Previous[J]!=GalleyDoors[J].Angle)return false;
    }
    return FMath::Abs(Door.Angle-Target)<.001f;
}
// The appliances have indexed mechanical controls only. Never award inventory or start a simulated recipe.
int32 AWayfarerCabinPresentation::TurnGalleyDial(const FVector& Eye,const FVector& Direction,int32 Step)
{
    if(FMath::Abs(Step)!=1 || Direction.Y>-.32)return -1;
    const double T=(-193.98-Eye.Y)/Direction.Y;
    if(T<1. || T>154.)return -1;
    const FVector Hit=Eye+T*Direction;
    for(int J=0;J<2;++J){
        auto* Dial=GalleyDials[J].Get();
        const FVector Centre(J?-84.4:-119.,-193.98,80.3);
        if(!Dial || FVector::DistSquared(Hit,Centre)>3.65*3.65)continue;
        GalleyPosition[J]=FMath::Clamp(GalleyPosition[J]+Step,0,J?8:5);
        const FQuat R(FVector::RightVector,FMath::DegreesToRadians((J?30.:48.)*GalleyPosition[J]));
        Dial->SetRelativeLocationAndRotation(Centre-R.RotateVector(Centre),R);
        return GalleyPosition[0]*10+GalleyPosition[1];
    }
    return -1;
}
