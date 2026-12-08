bool AWayfarerMechanisms::ToggleVentCover(ACharacter* Person){
    if(!Person||!Docked||!Landed||RoofClimber.IsValid()||!Nodes.Contains(TEXT("Vent935Cover")))return false;
    const FVector Feet=GetActorTransform().InverseTransformPosition(Person->GetActorLocation())-FVector(0,0,Person->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
    if(FVector::Dist2D(Feet,@LATCH@)>80.||FMath::Abs(Feet.Z-@LATCH@.Z)>30.||Feet.Y>-256.)return false;
    RoofVentRequested=!RoofVentRequested;return true;
}
void AWayfarerMechanisms::AdvanceVentCover(float Dt){
    if(!Nodes.Contains(TEXT("Vent935Cover")))return;
    const float Old=RoofVentTravel;
    RoofVentTravel=FMath::FInterpConstantTo(Old,RoofVentRequested?1.f:0.f,Dt,.78f);
    if(Old==RoofVentTravel)return;
    const FVector Pivot=@HINGE@,Latch=@LATCH@;
    const FQuat Door(@AXIS@,FMath::DegreesToRadians(-78.*RoofAccess::Ease(RoofVentTravel,.16,1.)));
    const FQuat Grip(@AXIS@,FMath::DegreesToRadians(-50.*RoofAccess::Ease(RoofVentTravel,0.,.20)));
    Nodes[TEXT("Vent935Cover")]->SetRelativeLocationAndRotation(Pivot,Door);
    Nodes[TEXT("Vent935Latch")]->SetRelativeLocationAndRotation(Pivot+Door.RotateVector(Latch-Pivot),Door*Grip);
}
