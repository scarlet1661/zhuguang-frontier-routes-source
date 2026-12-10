// Shared by the local player and the isolated ray fixture. Ship space, centimetres.
int32 AWayfarerCabinPresentation::AdjustMessWheel(FVector Eye,FVector Dir,int32 Step){
    if(!MessGlass.IsValid() || !MessPanel.IsValid() || !WheelPage.IsValid() || !WheelLight.IsValid() || FMath::Abs(Step)!=1)return -1;
    const FVector Shaft(0,FMath::Cos(.12),-FMath::Sin(.12));
    const FVector Up(0,-Shaft.Z,Shaft.Y);
    const FVector Origin=FVector(242,286.6604227,125.0055868)-3.33*Shaft-21.45*Up;
    const double Cos=Dir.Dot(Shaft);
    if(Cos<.30)return -1;
    const double T=(Origin-Eye).Dot(Shaft)/Cos;
    if(T<1. || T>145.)return -1;
    const FVector Hit=Eye+T*Dir;
    for(int32 I=0;I<2;++I){
        const FVector Axis=Origin+FVector(I?26.9:15.5,0,0);
        if(FVector::DistSquared(Hit,Axis)>3.1*3.1)continue;
        if(I)MessPanel->Level=FMath::Clamp(MessPanel->Level+Step,0,4);
        else MessPanel->Page=1-MessPanel->Page;
        const FQuat Turn(Shaft,FMath::DegreesToRadians(I?(MessPanel->Level-4)*28.:MessPanel->Page*45.));
        (I?WheelLight:WheelPage)->SetRelativeLocationAndRotation(Axis-Turn.RotateVector(Axis),Turn);
        MessPanel->Invalidate(EInvalidateWidgetReason::Paint);
        MessGlass->RequestRedraw();
        return MessPanel->Page*10+MessPanel->Level;
    }
    return -1;
}
