"""Walkthrough witness for actual capsule motion, changing light and takeoff."""
def stage(here,source,cabin,full=False):
    def bind(file,match,with_text):
        text=file.read_text('utf8')
        if text.count(match)!=1:raise ValueError((file,match))
        file.write_text(text.replace(match,with_text),'utf8')
    field="TWeakObjectPtr<ULightComponent> ReadingSource;"
    bind(source/'WayfarerCabinPresentation.h',field,field+'\n    TWeakObjectPtr<UMaterialInstanceDynamic> ReadingLens;')
    hook='BindCabinKey(S(D,"name"),C);'
    bind(source/'WayfarerKestrelHelm.cpp',hook,hook+"""
                if(PartName==TEXT("BerthMinus")){
                    AActor* LampShell=Actors.FindRef(TEXT("part_00159"));
                    auto* Disc=LampShell?LampShell->FindComponentByClass<UStaticMeshComponent>():nullptr;
                    for(TActorIterator<AActor> It(GetWorld());It;++It){
                        if(!It->ActorHasTag(TEXT("light_part_01315")))continue;
                        ReadingSource=It->FindComponentByClass<ULightComponent>();
                        break;
                    }
                    if(Disc && Diffuser && Disc->GetNumMaterials()==1)
                        ReadingLens=Disc->CreateDynamicMaterialInstance(0,Diffuser);
                    if(!ReadingSource.IsValid()||!ReadingLens.IsValid()){
                        Status.MissingAssets.Add(TEXT("01315:reading_light_or_lens"));
                        return;
                    }
                    ReadingRated=ReadingSource->Intensity;
                    ReadingLens->SetVectorParameterValue(TEXT("SurfaceEmission"),FLinearColor(1.05f,.644f,.318f));
                }else if(PartName==TEXT("RouteMinus")||PartName==TEXT("RoutePlus")){
                    // Only change the etch inlay on these two keycaps. Keep the parent steel and rubber intact.
                    UMaterialInstanceDynamic* Ink=nullptr;
                    for(int32 P=0;P<C->GetNumMaterials();++P){
                        const auto* Mat=C->GetMaterial(P);
                        if(Diffuser && Mat && Mat->GetFName()==TEXT("MI_Field_directionally_brushed_clip_ste_e866444"))
                            Ink=C->CreateDynamicMaterialInstance(P,Diffuser);
                    }
                    if(!Ink){Status.MissingAssets.Add(PartName+TEXT(":etch"));return;}
                    Ink->SetVectorParameterValue(TEXT("SurfaceEmission"),FLinearColor(.04f,.052f,.05f));
                }""")
    base=(here/'local_keys1074.inl').read_text('utf8')
    if full:
        bind(cabin,'FVector(213.8,281.96402','FVector(221.1,281.96402')
        bind(cabin,'TEXT("RoutePlus"), FVector(221.1','TEXT("RoutePlus"), FVector(213.8')
        # The bed edge stops a 32 cm capsule short of the wall. Only the berth pair
        # needs the longer ray from the standing eye. Keep the original occlusion test.
        bind(cabin,"Depth>150.","Depth>(I<3?150.:168.)")
    bind(cabin,base[base.index('        if(!ReadingSource.IsValid()){'):base.index('        if(!ReadingSource.IsValid())return false;')],'')
    intensity="ReadingSource->SetIntensity(ReadingRated*ReadingGain);"
    bind(cabin,intensity,intensity+'\n            if(ReadingLens.IsValid())ReadingLens->SetVectorParameterValue(TEXT("SurfaceEmission"),FLinearColor(1.05f,.644f,.318f)*ReadingGain);')
    path=source/'HelmInstallAudit.inl'
    p=path.read_text('utf8')
    before='    const double SimStartSec=FPlatformTime::Seconds();'
    marker='if(!R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("probeKey"))){'
    after='        Samples.Add(V(SampleObj).Data);'
    for word in [before,marker,after]:assert p.count(word)==1,word
    p=p.replace(before,(here/'tour1076.inl').read_text('utf8')+'\n'+before)
    p=p.replace(marker,'''    if(Track){
        if(D->HasField(TEXT("body")))E=Pilot.GetActorLocation()+FVector(0,0,76);
        if(B(D,"atTable"))E=R.Cabin->MessEye;
        if(B(D,"guestView")||B(D,"bodyFacing")){
            const FVector Look=PC->GetControlRotation().Vector();
            T=E+150.*Look;
        }
        if(!B(D,"flightWitness")){
            const FRotator ViewRot=(T-E).Rotation();
            PC->SetControlRotation(ViewRot);
            Pilot.Camera->bUsePawnControlRotation=false;
            Pilot.Camera->SetWorldLocationAndRotation(E,ViewRot);
            if(!WarmFrames && D->HasField(TEXT("act"))){
                TrackUse=R.InteractionTarget();
                if(!TrackUse.IsEmpty() && TrackUse==S(D,"act"))R.Interact();
            }
        }
    }
'''+marker)
    p=p.replace(after,'''        if(Track){
            const auto* BodyShape=Pilot.GetCapsuleComponent();
            auto* Galley=&(*R.Cabin);
            SampleObj->SetStringField(TEXT("responseToE"),TrackUse);
            SampleObj->SetStringField(TEXT("blocker"),TrackHit);
            SampleObj->SetStringField(TEXT("capsuleCenter"),Pilot.GetActorLocation().ToString());
            SampleObj->SetNumberField(TEXT("capsuleRadiusCm"),BodyShape->GetScaledCapsuleRadius());
            SampleObj->SetNumberField(TEXT("capsuleHeightCm"),2.f*BodyShape->GetScaledCapsuleHalfHeight());
            SampleObj->SetNumberField(TEXT("pathCm"),JourneyTravel);
            SampleObj->SetNumberField(TEXT("clock60"),JourneyTick);
            SampleObj->SetNumberField(TEXT("speed"),G.Flight.Speed);
            SampleObj->SetNumberField(TEXT("yawRadians"),G.Flight.State.Yaw);
            SampleObj->SetNumberField(TEXT("diningDisplay"),Galley->MessReadback());
            SampleObj->SetNumberField(TEXT("mealPressure"),Galley->MessWeight);
            SampleObj->SetNumberField(TEXT("sitTravel"),Galley->MessTravel);
            SampleObj->SetBoolField(TEXT("mealGuest"),Galley->MessGuest.IsValid());
            SampleObj->SetBoolField(TEXT("warming"),Galley->IsWarmerOn());
            SampleObj->SetNumberField(TEXT("swayU"),Galley->FabricTilt.X);
            SampleObj->SetNumberField(TEXT("swayV"),Galley->FabricTilt.Y);
            SampleObj->SetNumberField(TEXT("twistMotion"),Galley->FabricTorsion.X);
            SampleObj->SetNumberField(TEXT("hemMotion"),Galley->FabricTorsion.Y);
            SampleObj->SetBoolField(TEXT("curtainLive"),Galley->BerthFabric.IsValid()&&!Galley->FabricFixture);
            SampleObj->SetNumberField(TEXT("readingGain"),Galley->ReadingGain);
            SampleObj->SetNumberField(TEXT("cargoFrame"),Galley->InspectAngle(2));
        }
'''+after)
    if full:
        p=p.replace('TEXT("cargoFrame"),Galley->InspectAngle(2)', 'TEXT("upperDegrees"),Galley->InspectAngle(4)')
        p=p.replace('Point[1]->AsNumber(),92.','Point[1]->AsNumber(),90.15')
        p=p.replace('Start[1]->AsNumber(),92.','Start[1]->AsNumber(),90.15')
        p=p.replace('if(D->HasField(TEXT("body")))E=Pilot.GetActorLocation()+FVector(0,0,76);','''if(D->HasField(TEXT("body")))E=Pilot.GetActorLocation()+FVector(0,0,76);
        if(Pilot.Seated&&!B(D,"flightWitness"))T=E+FVector(200,0,0);''')
        p=p.replace('if(!TrackUse.IsEmpty() && TrackUse==S(D,"act"))R.Interact();','''if(!TrackUse.IsEmpty() && TrackUse==S(D,"act")){
                    R.Interact();
                    if(Pilot.Seated){E=Pilot.GetActorLocation()+FVector(0,0,76);T=E+FVector(200,0,0);}
                }''')
        p=p.replace('SampleObj->SetStringField(TEXT("blocker"),TrackHit);','''SampleObj->SetStringField(TEXT("blocker"),TrackHit);
            SampleObj->SetBoolField(TEXT("atHelm"),Pilot.Seated);''')
    path.write_text(p,encoding="utf8")
