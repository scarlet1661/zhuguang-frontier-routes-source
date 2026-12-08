    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume independent C03 campaign")))return Result(false);
            ActionsDone=true; Loaded=Clone(G.Session.Data()); return {};
        }
        if(++Warm<30)return {};
        if(!Step){
            if(!Need(R.VesselBinding&&R.VesselBinding->IsC03()&&R.VesselPlayerRoot.IsValid()&&R.VesselBinding->BoardingReady(),
                     TEXT("docked C03 and extended boarding assembly")))return Result(false);
            const FTransform T=R.VesselPlayerRoot->GetComponentTransform();
            const FVector Start=T.TransformPosition(FVector(160,345,61)),End=T.TransformPosition(FVector(160,200,61));
            FCollisionQueryParams Q(SCENE_QUERY_STAT(C03Airlock821),false,&Pilot);
            const auto Shape=FCollisionShape::MakeCapsule(32,89);
            FHitResult Closed,Opened;
            const FString Dock=G.Flight.State.Dock;
            G.Flight.State.Dock.Empty();
            R.VesselBinding->Advance(3.2f);
            const bool IsClosed=R.VesselBinding->Stowed();
            const bool Obstructed=R.GetWorld()->SweepSingleByChannel(Closed,Start,End,FQuat::Identity,ECC_Pawn,Shape,Q);
            G.Flight.State.Dock=Dock;
            R.VesselBinding->Advance(3.2f);
            const bool IsOpen=R.VesselBinding->BoardingReady();
            const bool Clear=!R.GetWorld()->SweepSingleByChannel(Opened,Start,End,FQuat::Identity,ECC_Pawn,Shape,Q);
            auto* HitParent=Closed.GetComponent()?Closed.GetComponent()->GetAttachParent():nullptr;
            const bool ExactDoor=HitParent&&HitParent->GetFName()==FName(TEXT("SM_C03_AirlockInnerDoor"));
            // Trace each actual cooked skin directly at the centroid of its recorded first triangle.
            const auto HullFace=[&](const TCHAR* Name0,FVector P,FVector P1,FVector P2){
                UPrimitiveComponent* C=nullptr;
                TArray<UPrimitiveComponent*> Parts;R.VesselPlayerRoot->GetOwner()->GetComponents(Parts);
                for(auto* Part:Parts)if(Part->GetFName()==FName(Name0)){C=Part;break;}
                if(!C||C->GetCollisionResponseToChannel(ECC_Pawn)!=ECR_Block)return false;
                const auto Mid=T.TransformPosition((P+P1+P2)/3.);
                const auto N=T.TransformVectorNoScale(FVector::CrossProduct(P1-P,P2-P).GetSafeNormal())*4.;
                FHitResult Hit;FCollisionQueryParams HullQ(SCENE_QUERY_STAT(C03Skin821),true);
                return C->LineTraceComponent(Hit,Mid+N,Mid-N,HullQ)||C->LineTraceComponent(Hit,Mid-N,Mid+N,HullQ);
            };
            const bool Inner=HullFace(TEXT("InnerSkinContact"),{915,0,-78.776},{915,182.492,-66.674},{925,179.766,-65.243});
            const bool Outer=HullFace(TEXT("OuterSkinContact"),{1200,105,30},{1200,104.4,34.2},{1175,137.482,29.319});
            Map Data=Make({{"normalEntry",true},{"closedDoorBlocked",Obstructed&&IsClosed&&ExactDoor},
                           {"openDoorClear",IsOpen&&Clear},{"innerSkinHit",Inner},{"outerSkinHit",Outer},
                           {"closedHit",GetNameSafe(Closed.GetComponent())},{"closedParent",GetNameSafe(HitParent)},
                           {"openHit",GetNameSafe(Opened.GetComponent())},{"normalSessionUnchanged",Equal(V(Loaded).Data,V(G.Session.Data()).Data)}});
            Data->SetBoolField(TEXT("passed"),B(Data,"closedDoorBlocked")&&B(Data,"openDoorClear")&&Inner&&Outer&&B(Data,"normalSessionUnchanged"));
            Data->SetArrayField(TEXT("samples"),Images);
            return Data;
        }
    }
