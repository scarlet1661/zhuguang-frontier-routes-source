    auto SampleParts = [&]() {
        TArray<UStaticMeshComponent*> All;
        R.Cargo->GetComponents(All);
        All.RemoveAll([](auto* C){return !C->ComponentHasTag(TEXT("BuckleReview"));});
        return All;
    };
    if (!ActionsDone) {
        if (!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("buckle: resume independent save"))) return Result(false);
        if (Pilot.Seated) Pilot.ToggleSeat();
        Pilot.SetExternal(false);
        Pilot.SetActorTickEnabled(false);
        G.SetPresentationView(false,false);
        R.RefreshInput();
        Loaded=Clone(G.Session.Data());
        ActionsDone=true;
        return {};
    }
    if (!Applied) {
        Layout(0);
        auto& Chosen=R.Cargo->Model.Visible[3].Cases[1];
        if (!Need(Chosen.ContentGood==TEXT("ore") && Chosen.Units==1,TEXT("marked case is lower front ore"))) return Result(false);
        if (Step%2) Chosen.Code=TEXT("BuckleReview");
        R.Cargo->Apply();
        Name=Step<2?TEXT("aisle-"):TEXT("close-");
        Name+=Step%2?TEXT("sample"):TEXT("stock");
        Applied=true;
        Warm=0;
    }
    R.Cabin->Apply(G,0,R.Ship->GetExtension());
    R.RefreshInput();
    const auto Ship=R.Ship->GetActorTransform();
    const FVector Local=Step<2?FVector(-200,30,166):FVector(-457.75,-70.35,166);
    const FRotator Angle=Step<2?FRotator(-2.7261769,-176.0995062,0):FRotator(-37.1206,-130.10091,0);
    Pilot.Camera->bUsePawnControlRotation=false;
    Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Local), Ship.TransformRotation(Angle.Quaternion()));
    Pilot.Camera->SetFieldOfView(76);
    if (++Warm<90) return {};
    if (!Pending) {
        auto Parts=SampleParts();
        if (!Need(Parts.Num()==Step%2 && Count()==104,TEXT("sample count and all cargo labels"))) return Result(false);
        if (Parts.Num() && !Need(Parts[0]->IsVisible() && Parts[0]->GetCollisionEnabled()==ECollisionEnabled::NoCollision &&
            Parts[0]->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles()==832 &&
            Parts[0]->GetMaterial(0)->GetName().Contains(TEXT("S1SecuredStrap")) &&
            Parts[0]->GetMaterial(1)->GetName()==TEXT("MI_cmat_0000") && Parts[0]->GetMaterial(2)->GetName()==TEXT("MI_cmat_0001"),
            TEXT("sample mesh, installed webbing, steel and frame"))) return Result(false);
        Images.Add(V(Make({{"file",Name+TEXT(".png")},{"cameraLocal",Local.ToString()},{"rotation",Angle.ToString()},
            {"fov",76},{"labels",Count()},{"sampleCount",Parts.Num()}})).Data);
        ShotPath=Directory/(Name+TEXT(".png"));
        FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
        Pending=true;
        return {};
    }
    if (IFileManager::Get().FileSize(*ShotPath)<=1024) return {};
    if (Step==3) {
        auto MarkedBay=R.Cargo->Model.Visible[3];
        auto Empty=Clone(Loaded);Set(Empty,"stage","available");Set(Empty,"loaded",0);
        auto E=M(Empty,"economy");Set(E,"ledger",List{});
        for(const auto& Good:WFEconomy::Goods(E)){Set(M(E,"hold")->GetObjectField(Good),"units",0);Set(M(E,"hold")->GetObjectField(Good),"cost",0);}
        auto Full=Clone(Empty);Set(M(M(M(Full,"economy"),"hold"),"ore"),"units",8);
        R.Cargo->Model.Finish(Full);R.Cargo->Apply();
        R.Cargo->Enqueue(Full,Empty);
        R.Cargo->Model.Carrier=MarkedBay; // Test payload; the native unloading timeline moves it.
        bool Moved=false;
        FVector First=FVector::ZeroVector;
        bool Seen=false;
        for(int T=0;T<9000 && R.Cargo->Model.Busy();++T){
            R.Cargo->Advance(.02f,true);
            if(!R.Cargo->Model.CarrierVisible) continue;
            for(auto* C:SampleParts()) if(C->IsVisible()){
                const FVector At=C->GetComponentLocation();
                if(!Seen){First=At;Seen=true;}
                Moved|=FVector::DistSquared(First,At)>100.;
            }
        }
        auto ReceivedParts=SampleParts();
        if(!Need(Moved && !R.Cargo->Model.Busy() && ReceivedParts.Num()==1 && ReceivedParts[0]->IsVisible(),
            TEXT("marked case travels on rover and arrives at warehouse")))return Result(false);
        R.Cargo->ClearWarehouse();R.Cargo->Model.Finish(Empty);R.Cargo->Apply();
        if(!Need(SampleParts().IsEmpty(),TEXT("no orphan buckle after warehouse cleared")))return Result(false);
        auto Receipt=Result(true);Set(Receipt,"normalEntry",true);Set(Receipt,"transferChecked",true);return Receipt;
    }
    ++Step;Applied=false;Pending=false;return {};
}
