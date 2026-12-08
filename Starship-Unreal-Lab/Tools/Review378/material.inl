// Isolated Shipping material comparison. No gameplay commands, asset writes or production installation.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images;
    static Map Loaded;static FString Name;
    static UStaticMeshComponent* Frame=nullptr;static UMaterialInterface* Original=nullptr;
    static UMaterialInstanceDynamic* Candidate=nullptr;
    struct FProtected { UStaticMeshComponent* C;TArray<UMaterialInterface*> M;FTransform T;ECollisionEnabled::Type Collision;bool Shadow; };
    static TArray<FProtected> Protected;static List MotionObserved;static int Transactions=0;
    auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"finalState",Clone(G.Session.Data())},{"phase",Phase},
        {"scope",FString(TEXT("testOnly runtime material instance; actual complete Shipping scene; no installation"))},{"transactionChecks",Transactions},{"naturalMotionObserved",MotionObserved}});};
    auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
    auto Same=[](const Map& A0,const Map& B0){return Equal(V(A0).Data,V(B0).Data);};
    auto Unchanged=[&](bool Transforms=false){for(const auto& P:Protected){
        if((Transforms&&!P.C->GetComponentTransform().Equals(P.T,.00001))||P.C->GetCollisionEnabled()!=P.Collision||P.C->CastShadow!=P.Shadow||P.C->GetNumMaterials()!=P.M.Num())return false;
        for(int J=0;J<P.M.Num();++J)if(P.C!=Frame&&P.C->GetMaterial(J)!=P.M[J])return false;
    }return Same(Loaded,G.Session.Data());};
    const FVector Eyes[]={FVector(-835,82.645,194.87),FVector(-905,107.645,201.87),FVector(-829,135.645,206.87)};
    const FVector Targets[]={FVector(-835,177.645,186.87),FVector(-835,181.645,186.87),FVector(-835,177.645,183.87)};
    const float Fovs[]={40,40,64};const TCHAR* Views[]={TEXT("front"),TEXT("oblique"),TEXT("work")};
    if(!ActionsDone){
        if(!Need(Phase==108&&G.Session.Dock()==TEXT("haven")&&I(G.Session.Data(),"credits")==919,TEXT("review374 isolated material comparison")))return Result(false);
        if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("review374 real resume")))return Result(false);
        if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
        const auto Station=FWayfarerGameplay::Stations().FindChecked(TEXT("engineering"));
        Pilot.SetActorLocation(AWayfarerMechanisms::Unity(Station.X,Station.Y,Station.Z)+FVector(0,0,92),false,nullptr,ETeleportType::TeleportPhysics);
        G.Feet=Station;G.SetPresentationView(false,false);R.RefreshInput();
        int Hits=0;
        for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);
            for(auto* C:Cs){if(!C->GetStaticMesh())continue;
                FProtected P;P.C=C;P.T=C->GetComponentTransform();P.Collision=C->GetCollisionEnabled();P.Shadow=C->CastShadow;
                for(int J=0;J<C->GetNumMaterials();++J)P.M.Add(C->GetMaterial(J));Protected.Add(P);
                if(C->GetStaticMesh()->GetName()==TEXT("batch_013_part_02611")){Frame=C;++Hits;}
            }
        }
        if(!Need(Hits==1&&Frame&&Frame->GetNumMaterials()==1,TEXT("review374 exact single frame component")))return Result(false);
        Original=Frame->GetMaterial(0);
        if(!Need(Original&&Original->GetName()==TEXT("MI_mat_0246"),TEXT("review374 original shared material identity")))return Result(false);
        Candidate=UMaterialInstanceDynamic::Create(Original,Frame,TEXT("OPT01_c1_frame_test"));
        Candidate->SetVectorParameterValue(TEXT("Tint"),FLinearColor(.03764705956f,.05647059083f,.06274510026f));
        Candidate->SetScalarParameterValue(TEXT("Family"),0);Candidate->SetScalarParameterValue(TEXT("Metallic"),0);
        Candidate->SetScalarParameterValue(TEXT("Roughness"),.7f);Candidate->SetScalarParameterValue(TEXT("Variation"),.12f);
        Candidate->SetScalarParameterValue(TEXT("Broad"),.03f);Candidate->SetScalarParameterValue(TEXT("Stain"),0);
        Candidate->AddToRoot();Loaded=Clone(G.Session.Data());
        if(!Need(Frame->Bounds.Origin.Equals(FVector(-835,187.645,186.87),60),TEXT("review374 camera uses native console coordinates")))return Result(false);
        ActionsDone=true;return {};
    }
    const int View=Step<6?Step/2:0;const bool UseCandidate=Step<6&&Step%2==1;
    if(!Applied){
        Name=Step==6?TEXT("front-restored"):FString::Printf(TEXT("%s-%s"),Views[View],UseCandidate?TEXT("candidate"):TEXT("original"));
        // Snapshot transforms immediately around the material operation, not over natural world ticks.
        for(auto& P:Protected){if(!P.C->GetComponentTransform().Equals(P.T,.00001)&&MotionObserved.Num()<24)
            MotionObserved.Add(V(Make({{"component",P.C->GetPathName()},{"step",Step},{"before",P.T.GetLocation().ToString()},{"after",P.C->GetComponentLocation().ToString()}})).Data);
            P.T=P.C->GetComponentTransform();}
        Frame->SetMaterial(0,UseCandidate?Candidate:Original);
        if(!Need(Unchanged(true),TEXT("review378 material mutation changes no unrelated transform/material/collision/shadow")))return Result(false);
        ++Transactions;Applied=true;Warm=0;
    }
    R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
    Pilot.Camera->bUsePawnControlRotation=false;
    Pilot.Camera->SetWorldLocationAndRotation(Eyes[View],(Targets[View]-Eyes[View]).Rotation());Pilot.Camera->SetFieldOfView(Fovs[View]);
    if(++Warm<75)return {};
    if(!Pending){
        if(!Need(Unchanged()&&Frame->GetMaterial(0)==(UseCandidate?Candidate:Original),TEXT("review374 other components and state unchanged")))return Result(false);
        float Rough=0,Family=0;FLinearColor Tint;
        Frame->GetMaterial(0)->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Roughness")),Rough);
        Frame->GetMaterial(0)->GetScalarParameterValue(FMaterialParameterInfo(TEXT("Family")),Family);
        Frame->GetMaterial(0)->GetVectorParameterValue(FMaterialParameterInfo(TEXT("Tint")),Tint);
        if(!Need(!UseCandidate||(FMath::IsNearlyEqual(Rough,.7f)&&Family==0&&Tint.Equals(FLinearColor(.03764705956f,.05647059083f,.06274510026f),.00001f)),TEXT("review374 parameter readback")))return Result(false);
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},{"firstScreen",false},
            {"candidate",UseCandidate},{"target",Frame->GetPathName()},{"material",Frame->GetMaterial(0)->GetName()},
            {"roughness",Rough},{"family",Family},{"tint",V(List{V(Tint.R).Data,V(Tint.G).Data,V(Tint.B).Data})},
            {"camera",Pilot.Camera->GetComponentLocation().ToString()},{"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"fov",Pilot.Camera->FieldOfView},
            {"protectedComponents",Protected.Num()},{"diagnostic",R.Cabin->Text(TEXT("engineering"))}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<250)return {};Need(false,TEXT("review374 capture timeout"));return Result(false);}
    if(Step==6){Frame->SetMaterial(0,Original);Candidate->RemoveFromRoot();
        if(!Need(Unchanged()&&Frame->GetMaterial(0)==Original,TEXT("review374 restoration and no persistent changes")))return Result(false);
        return Result(true);
    }
    ++Step;Applied=Pending=false;Warm=0;return {};
}
