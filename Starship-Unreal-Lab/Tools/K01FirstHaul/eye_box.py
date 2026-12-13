"""At the original helm eye, keep the horizon AND the E2 in the cone.
Never recenter an existing save, a focus zoom, or a player's head turn.
"""
def install(read,write,unit,patch,version):
    name='WayfarerCharacter.cpp'
    s=read(name)
    s=patch(s,'if(Controller)Controller->SetControlRotation(FRotator::ZeroRotator);',
        'if(Controller)Controller->SetControlRotation(FRotator(-8.,0.,0.));')
    s=patch(s,'Camera->SetFieldOfView(76);}',
        'Camera->SetFieldOfView(Seated&&!HasVesselSeat()?96.f:76.f);}')
    s=patch(s,'if(!External)Camera->SetFieldOfView(FMath::FInterpConstantTo(Camera->FieldOfView,ScreenFocused?42:76,Dt,170));',
        """if(!External){
        const double Sit=StepThrough?StepProgress*StepProgress*(3.-2.*StepProgress):(Seated?1.:0.);
        const float Framing=HasVesselSeat()?76.f:float(76.+20.*Sit);
        Camera->SetFieldOfView(FMath::FInterpConstantTo(Camera->FieldOfView,ScreenFocused?42.f:Framing,Dt,170.f));
    }""")
    write(name,s)
    name='WayfarerWorkbench298.inl'
    # Clear the seated pilot's line of sight to the lip of the pad and to E2.
    s=read(name)
    s=patch(s,'const bool RaisedDock=UI.Docked&&G.Seated&&Runtime->VesselBinding&&Runtime->VesselBinding->IsC03();',
        'const bool RaisedDock=UI.Docked&&G.Seated&&(!G.External||(Runtime->VesselBinding&&Runtime->VesselBinding->IsC03()));')
    write(name,s)
