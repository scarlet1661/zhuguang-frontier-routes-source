"""Locate the exterior sign on the actual formed return. The two sides now refer to the same hatch."""
def install(read,write,patch,unit,enamel=False):
    file='WayfarerFreightArt.h'
    old='TEXT("text_part_01113"),FVector(0.0,401.8,251.5)'
    if enamel:
        old+=',FVector(-45.043,-10.685,-5.8),FVector(44.791,9.629,5.8)'
        new='TEXT("text_part_01113"),FVector(0.0,362.7,257.95),FVector(-46.,0.,-5.8),FVector(46.,.42,5.8)'
        write(file,patch(read(file),old,new))
    else:
        write(file,patch(read(file),old,'TEXT("text_part_01113"),FVector(0.0,363.38003,257.95)'))
    file='WayfarerCabinPresentation.cpp'
    if enamel:
        source=patch(read(file),'auto Mesh=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/Wayfarer/Runtime/FreightArt132/Signs/"))+Sign.Name));','''const bool Exterior=FCString::Strcmp(Sign.Name,TEXT("SIGN_Airlock"))==0;
        auto Mesh=LoadObject<UStaticMesh>(nullptr,Exterior?TEXT("/Game/FirstHaulSill/SM_SillOuter.SM_SillOuter"):
            *(FString(TEXT("/Game/Wayfarer/Runtime/FreightArt132/Signs/"))+Sign.Name));''')
        source=patch(source,'if(C&&C->GetStaticMesh()){auto B=C->GetStaticMesh()->GetBoundingBox();','''if(C&&C->GetStaticMesh()&&C->GetFName()==FName(TEXT("SIGN_Airlock")))
            Good&=C->GetStaticMesh()->GetPathName()==TEXT("/Game/FirstHaulSill/SM_SillOuter.SM_SillOuter");
        if(C&&C->GetStaticMesh()){auto B=C->GetStaticMesh()->GetBoundingBox();''')
    else:
        source=patch(read(file),'C->SetRelativeLocation(Sign.Position);','''C->SetRelativeLocation(Sign.Position);
        if(C->GetFName()==FName(TEXT("SIGN_Airlock")))
            C->SetRelativeRotation(FRotator(0.,12.582936,0.));''')
        source=patch(source,'C->GetRelativeRotation().IsNearlyZero(.001);','''(C->GetFName()==FName(TEXT("SIGN_Airlock"))?
            C->GetRelativeRotation().Equals(FRotator(0.,12.582936,0.),.001):C->GetRelativeRotation().IsNearlyZero(.001));''')
    write(file,source)
    file='WayfarerKestrelHelm.cpp'
    s=patch(read(file),'static void Plate(AActor& Owner',unit('sill_bracket.inl')+'\nstatic void Plate(AActor& Owner')
    write(file,patch(s,'    // part_00914:', '    SeatOuterPlate(Owner,Rack,Enamel);\n    // part_00914:'))
    file='WayfarerClientHUD.cpp'
    s=patch(read(file),'#include "WayfarerCharacter.h"','#include "WayfarerCharacter.h"\n#include "WayfarerMechanisms.h"')
    # Only the idle seat/boarding hint can change. Cargo, saving, faults,
    # mooring restrictions, objectives and actual interactable actions win.
    s=patch(s,'        return FlightUI.Next;', '''        const auto* Person=Runtime->Player.Get();
        const auto& G=*Runtime->Game;
        if(Person && !G.Seated && !G.External && !G.Cargo.UsesCustomRig()
            && !G.Flight.State.Dock.IsEmpty() && Runtime->Ship && Runtime->Ship->BoardingReady()
            && (FlightUI.Next==WFUI225::Copy(TEXT("hud.next.sit")) ||
                FlightUI.Next==WFUI225::Copy(TEXT("hud.next.board")))){
            const FVector Feet=Person->GetActorLocation();
            const FVector Dir=Person->GetControlRotation().Vector().GetSafeNormal2D();
            // Starboard door, then the forward-facing flight of steps.
            const bool AtGate=Feet.Y>=-35 && Feet.Y<332 && FMath::Abs(Feet.X)<148
                && Dir.Y>.27 && FMath::Abs(Feet.X+FMath::Max(0.,314.-Feet.Y)*Dir.X/Dir.Y)<112.;
            const bool OnLanding=Feet.Y>=332 && Feet.Y<=594 && Feet.X>=-98 && Feet.X<125
                && (Dir.Y>.51 || (Dir.X>.51 && Dir.Y>-.4));
            if((AtGate||OnLanding)&&Feet.Z>48.&&Feet.Z<150.)return TEXT("沿舷梯下船");
        }
        return FlightUI.Next;''')
    write(file,s)
