// MAIN380 synthetic cargo in a real Shipping scene; no campaign mutation or installation.
Map Terminal372(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images,Metrics;static Map Loaded;static FString Name;
    const bool CPU=FParse::Param(FCommandLine::Get(),TEXT("WayfarerCargo380CPU"));
    auto Need=[&](bool OK,const TCHAR* Why){return Check(Why,OK);};
    auto Result=[&](bool Pass){return Make({{"passed",Pass},{"samples",Images},{"finalState",Clone(G.Session.Data())},{"phase",Phase},{"checks380",Metrics},{"testOnly",true},{"syntheticCargoLayout",true},{"normalSessionUnchanged",Loaded.IsValid()&&Equal(V(Loaded).Data,V(G.Session.Data()).Data)}});};
    auto Count=[&](){int N=0;TArray<UStaticMeshComponent*> Cs;R.Cargo->GetComponents(Cs);for(auto* C:Cs)N+=C->ComponentHasTag(TEXT("Cargo380Graphic"));return N;};
    auto Inspect=[&](){List Rows;TArray<UStaticMeshComponent*> Cs;R.Cargo->GetComponents(Cs);bool OK=true;
        for(auto* C:Cs)if(C->ComponentHasTag(TEXT("Cargo380Graphic"))){
            auto* P=C->GetAttachParent();const auto& Data=C->GetCustomPrimitiveData().Data;
            OK&=P&&P->GetAttachParent()&&C->GetCollisionEnabled()==ECollisionEnabled::NoCollision&&!C->CastShadow&&Data.Num()>=4&&C->GetNumMaterials()==1&&C->GetMaterial(0)&&C->GetMaterial(0)->GetName()==TEXT("MI_CargoLabel_Graphic");
            if(P)OK&=C->GetComponentTransform().Equals(C->GetRelativeTransform()*P->GetComponentTransform(),.001);
            Rows.Add(V(Make({{"cell",C->ComponentTags[1].ToString()},{"face",C->ComponentTags[2].ToString()},{"world",C->GetComponentLocation().ToString()},{"relative",C->GetRelativeLocation().ToString()},{"visible",C->IsVisible()},{"asset",C->GetStaticMesh()->GetPathName()},{"uvCount",Data.Num()}})).Data);
        }return Make({{"passed",OK},{"count",Rows.Num()},{"labels",Rows}});
    };
    auto Layout=[&](int Pair){
        R.Cargo->Model.Finish(Loaded);R.Cargo->Apply();
        for(int J=0;J<5;++J){TArray<Map> Cells;
            for(int K=0;K<FWayfarerCargo::BayCapacity[J];++K){
                FString Good;
                if(J==3)Good=Pair==0?(K%4==1?TEXT("ore"):K%4==3?TEXT("parts"):TEXT("food")):(K%4==1?TEXT("water"):TEXT("food"));
                else Good=J==1?TEXT("parts"):J==2?(K%2?TEXT("food"):TEXT("water")):J==4?TEXT("medicine"):TEXT("");
                Cells.Add(Make({{"kind",J==1?"equipment":"supplies"},{"role","contract"},{"label_good",Good},{"label_name",Good.IsEmpty()?TEXT("货物"):WFEconomy::GoodName(Good)}}));
            }
            R.Cargo->Model.Visible[J]=FWayfarerCargo::Profile(Cells,J);R.Cargo->Model.BayVisible[J]=true;
        }
        R.Cargo->Apply();
    };
    if(!ActionsDone){
        if(!Need(Phase==108&&I(G.Session.Data(),"credits")==919,TEXT("review380 isolated cargo labels")))return Result(false);
        if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("review380 real title resume")))return Result(false);
        auto* LabelMat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Cargo380/MI_CargoLabel_Graphic.MI_CargoLabel_Graphic"));
        auto* LabelP2=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Cargo380/SM_CargoLabel_P2.SM_CargoLabel_P2"));
        auto* LabelP3=LoadObject<UStaticMesh>(nullptr,TEXT("/Game/Cargo380/SM_CargoLabel_P3.SM_CargoLabel_P3"));
        Metrics.Add(V(Make({{"materialLoaded",LabelMat!=nullptr},{"p2Loaded",LabelP2!=nullptr},{"p3Loaded",LabelP3!=nullptr}})).Data);
        if(!Need(LabelMat&&LabelP2&&LabelP3,TEXT("review380 cooked label assets available")))return Result(false);
        if(Pilot.Seated)Pilot.ToggleSeat();Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);G.SetPresentationView(false,false);R.RefreshInput();Loaded=Clone(G.Session.Data());
        // Same public transfer model and adapter used by real loading/unloading; synthetic maps only.
        auto Empty=Clone(Loaded);Set(Empty,"stage","available");Set(Empty,"loaded",0);auto E=M(Empty,"economy");Set(E,"ledger",List{});
        for(const auto& Good:WFEconomy::Goods(E)){Set(M(E,"hold")->GetObjectField(Good),"units",0);Set(M(E,"hold")->GetObjectField(Good),"cost",0);}
        auto Full=Clone(Empty);Set(M(M(M(Full,"economy"),"hold"),"ore"),"units",8);
        R.Cargo->Model.Finish(Empty);R.Cargo->Apply();const int Base=R.Cargo->GetComponents().Num();
        R.Cargo->Enqueue(Empty,Full);bool Carried=false;for(int T=0;T<9000&&R.Cargo->Model.Busy();++T){R.Cargo->Advance(.02f,true);Carried|=R.Cargo->Model.CarrierVisible;if(!B(Inspect(),"passed"))return Result(false);}
        Metrics.Add(V(Make({{"carried",Carried},{"busy",R.Cargo->Model.Busy()},{"loadingLabels",Count()},{"loadingSnapshot",Inspect()}})).Data);
        if(!Need(Carried&&!R.Cargo->Model.Busy()&&Count()==32,TEXT("review380 loading: 8 cases follow native carrier and bay")))return Result(false);
        R.Cargo->Enqueue(Full,Empty);for(int T=0;T<9000&&R.Cargo->Model.Busy();++T){R.Cargo->Advance(.02f,true);if(!B(Inspect(),"passed"))return Result(false);}
        if(!Need(!R.Cargo->Model.Busy()&&R.Cargo->Model.Received.Num()>0&&Count()==32,TEXT("review380 unload: labels follow received cases")))return Result(false);
        R.Cargo->ClearWarehouse();R.Cargo->Model.Finish(Empty);R.Cargo->Apply();
        if(!Need(Count()==0&&R.Cargo->GetComponents().Num()==Base,TEXT("review380 cleanup no label or widget residue")))return Result(false);
        Metrics.Add(V(Make({{"loadingUnloading",true},{"cleanup",true},{"componentsBaseline",Base},{"sessionUnchanged",Equal(V(Loaded).Data,V(G.Session.Data()).Data)}})).Data);
        ActionsDone=true;return {};
    }
    if(!Applied){Layout(Step==0?0:1);Name=Step==0?TEXT("ore-parts-F12"):Step==1?TEXT("water-food-F12"):TEXT("water-food-side-diagnostic");Applied=true;Warm=0;}
    R.Cabin->Apply(G,0,R.Ship->GetExtension());R.RefreshInput();
    const FTransform Ship=R.Ship->GetActorTransform();const FVector Local=Step==2?FVector(-200,-30,166):FVector(-200,30,166);
    Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Local),Ship.TransformRotation(FRotator(-2.7261769,-176.0995062,0).Quaternion()));Pilot.Camera->SetFieldOfView(76);
    if(CPU){auto Info=Inspect();Metrics.Add(V(Info).Data);if(!Need(B(Info,"passed")&&I(Info,"count")==104,TEXT("review380 native assets, all mounts and material in packaged NullRHI")))return Result(false);R.Cargo->Model.Finish(Loaded);R.Cargo->Apply();return Result(true);}
    if(++Warm<90)return {};
    if(!Pending){auto Info=Inspect();if(!Need(B(Info,"passed")&&I(Info,"count")==104&&Equal(V(Loaded).Data,V(G.Session.Data()).Data),TEXT("review380 graphic invariants and session preserved")))return Result(false);
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"state",Clone(G.Session.Data())},{"firstScreen",false},{"labels",Info},{"cameraLocal",Local.ToString()},{"cameraWorld",Pilot.Camera->GetComponentLocation().ToString()},{"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"fov",76},{"sameF12",Step<2}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};Need(false,TEXT("review380 screenshot timeout"));return Result(false);}
    if(Step==2){R.Cargo->Model.Finish(Loaded);R.Cargo->Apply();return Result(true);}++Step;Applied=Pending=false;return {};
}
