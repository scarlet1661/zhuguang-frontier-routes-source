// MAIN379: fixed isolated one-component visibility diagnosis. Never installed.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images,Identities;
    static Map Loaded;static FString Name;
    struct FProtected {UStaticMeshComponent* C;TArray<UMaterialInterface*> M;FTransform T;ECollisionEnabled::Type Collision;bool Shadow,Visible;};
    static TArray<FProtected> Protected;static TArray<UStaticMeshComponent*> Targets;
    const TCHAR* IDs[]={TEXT("01838"),TEXT("01839"),TEXT("01821"),TEXT("01822"),TEXT("01823"),TEXT("02243"),TEXT("02460"),TEXT("02461"),TEXT("02462"),TEXT("02463"),TEXT("02464"),TEXT("02465"),TEXT("02466")};
    auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"finalState",Clone(G.Session.Data())},{"phase",Phase},
        {"scope",FString(TEXT("testOnly single-component visibility; actual Shipping scene; fixed pilot camera; no installation"))},{"components",Identities}});};
    auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
    auto Restore=[&](){for(auto& P:Protected)P.C->SetVisibility(P.Visible,false);};
    auto Unchanged=[&](UStaticMeshComponent* Hidden,bool Transforms=false){for(const auto& P:Protected){
        if((Transforms&&!P.C->GetComponentTransform().Equals(P.T,.00001))||P.C->GetCollisionEnabled()!=P.Collision||P.C->CastShadow!=P.Shadow||P.C->GetNumMaterials()!=P.M.Num()||P.C->IsVisible()!=(P.C==Hidden?false:P.Visible))return false;
        for(int J=0;J<P.M.Num();++J)if(P.C->GetMaterial(J)!=P.M[J])return false;
    }return Equal(V(Loaded).Data,V(G.Session.Data()).Data);};
    if(!ActionsDone){
        if(!Need(Phase==108&&G.Session.Dock()==TEXT("haven")&&I(G.Session.Data(),"credits")==919,TEXT("review374 isolated material comparison")))return Result(false);
        if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("review379 real resume")))return Result(false);
        if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);
        G.SetPresentationView(false,false);R.RefreshInput();Targets.SetNum(UE_ARRAY_COUNT(IDs));
        for(TActorIterator<AActor> It(R.GetWorld());It;++It){TArray<UStaticMeshComponent*> Cs;It->GetComponents(Cs);
            for(auto* C:Cs){UStaticMesh* Mesh=C->GetStaticMesh();if(!Mesh)continue;
                FProtected P;P.C=C;P.T=C->GetComponentTransform();P.Collision=C->GetCollisionEnabled();P.Shadow=C->CastShadow;P.Visible=C->IsVisible();
                for(int J=0;J<C->GetNumMaterials();++J)P.M.Add(C->GetMaterial(J));Protected.Add(P);
                for(int J=0;J<UE_ARRAY_COUNT(IDs);++J)if(Mesh->GetName().EndsWith(FString(TEXT("_part_"))+IDs[J])){
                    if(!Need(!Targets[J],TEXT("review379 unique native component")))return Result(false);Targets[J]=C;
                    List Mats;for(auto* M:P.M)Mats.Add(V(M?M->GetPathName():TEXT("null")).Data);
                    Identities.Add(V(Make({{"id",FString(IDs[J])},{"component",C->GetPathName()},{"asset",Mesh->GetPathName()},
                        {"materials",Mats},{"visible",P.Visible},{"actorHidden",C->GetOwner()->IsHidden()},{"shadow",P.Shadow},{"collision",int(P.Collision)},
                        {"location",C->GetComponentLocation().ToString()},{"rotation",C->GetComponentRotation().ToString()},{"scale",C->GetComponentScale().ToString()},
                        {"boundsOrigin",C->Bounds.Origin.ToString()},{"boundsExtent",C->Bounds.BoxExtent.ToString()},{"lods",Mesh->GetNumLODs()}})).Data);
                }
            }
        }
        for(auto* T:Targets)if(!Need(T!=nullptr,TEXT("review379 all fixed candidates found")))return Result(false);
        Loaded=Clone(G.Session.Data());ActionsDone=true;return {};
    }
    UStaticMeshComponent* Hidden=Step>0&&Step<=Targets.Num()?Targets[Step-1]:nullptr;
    if(!Applied){
        Name=Step==0?TEXT("baseline"):Hidden?FString(TEXT("hide-"))+IDs[Step-1]:TEXT("restored");
        for(auto& P:Protected)P.T=P.C->GetComponentTransform();Restore();if(Hidden)Hidden->SetVisibility(false,false);
        if(!Need(Unchanged(Hidden,true),TEXT("review379 visibility-only transaction"))){Restore();return Result(false);}Applied=true;Warm=0;
    }
    R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
    Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(FVector(725,0,187),FRotator::ZeroRotator);Pilot.Camera->SetFieldOfView(76);
    if(++Warm<90)return {};
    if(!Pending){
        if(!Need(Unchanged(Hidden),TEXT("review379 only selected visibility differs; state protected"))){Restore();return Result(false);}
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},{"firstScreen",false},
            {"hidden",Hidden?Hidden->GetPathName():TEXT("")},{"camera",Pilot.Camera->GetComponentLocation().ToString()},
            {"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"fov",Pilot.Camera->FieldOfView},{"protectedComponents",Protected.Num()}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Restore();Need(false,TEXT("review379 capture timeout"));return Result(false);}
    if(Step==Targets.Num()+1){Restore();if(!Need(Unchanged(nullptr),TEXT("review379 restored all visibility and persistent state")))return Result(false);return Result(true);}
    ++Step;Applied=Pending=false;Warm=0;return {};
}
