"""Add two damped torsional modes to the isolated client's existing velocity-driven cloth."""
def stage(source, apply, clear_alpha=False):
    header = source / "WayfarerCabinPresentation.h"
    audit = source / "HelmInstallAudit.inl"

    def replace(path, old, new):
        data = path.read_text(encoding="utf8")
        if data.count(old) != 1:
            raise ValueError((path, old))
        path.write_text(data.replace(old, new), encoding="utf8")

    replace(header, "    float FabricSpeed=0.f", """    FVector2f FabricTorsion=FVector2f::ZeroVector, FabricTorsionRate=FVector2f::ZeroVector;
    float FabricSpeed=0.f""")
    replace(apply, "FabricRate.IsZero())return;", """FabricRate.IsZero() && FabricTorsion.IsZero() && FabricTorsionRate.IsZero())return;""")
    replace(apply, "        FabricRate+=((", """        // The nearer hem opens first. The far side is pulled across the gathered width through the tie.
        const float TwistTarget=.70f*Target.X-1.55f*Target.Y;
        const float FanTarget=1.35f*Target.Y+.55f*Target.X;
        FabricTorsionRate.X+=((TwistTarget-FabricTorsion.X)*42.f-7.f*FabricTorsionRate.X)*H;
        FabricTorsionRate.Y+=((FanTarget-FabricTorsion.Y)*16.f-4.6f*FabricTorsionRate.Y)*H;
        FabricTorsion+=FabricTorsionRate*H;
        FabricRate+=((""")
    replace(apply, '    MID->SetVectorParameterValue(TEXT("CurtainRate"),FLinearColor(FabricRate.X,FabricRate.Y,0,0));', '''    if(Target.IsNearlyZero(1.e-6f) && FabricTorsion.IsNearlyZero(2.e-5f) && FabricTorsionRate.IsNearlyZero(1.e-4f)){
        FabricTorsion=FabricTorsionRate=FVector2f::ZeroVector;
    }
    MID->SetVectorParameterValue(TEXT("CurtainRate"),FLinearColor(FabricRate.X,FabricRate.Y,FabricTorsion.X,FabricTorsion.Y));''')
    replace(apply, "    FabricFixture=true;\n    FabricRate", "    FabricFixture=true;\n    FabricTorsion=FabricTorsionRate=FVector2f::ZeroVector;\n    FabricRate")
    if clear_alpha:
        replace(apply,'SetVectorParameterValue(TEXT("CurtainRate"),FLinearColor::Black)',
                      'SetVectorParameterValue(TEXT("CurtainRate"),FLinearColor(0,0,0,0))')
    replace(audit, '            SampleObj->SetNumberField(TEXT("rateY"),R.Cabin->FabricRate.Y);', '''            SampleObj->SetNumberField(TEXT("rateY"),R.Cabin->FabricRate.Y);
            SampleObj->SetNumberField(TEXT("fabricTwist"),R.Cabin->FabricTorsion.X);
            SampleObj->SetNumberField(TEXT("fabricFan"),R.Cabin->FabricTorsion.Y);''')
