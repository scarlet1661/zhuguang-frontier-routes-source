if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabinet725"))){
        if (!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("resume cabinet inspection fixture"))) return Result(false);
            if(Pilot.Seated) Pilot.ToggleSeat();
            Pilot.SetExternal(false);
            Pilot.SetActorTickEnabled(false);
            G.SetPresentationView(false,false);
            R.RefreshInput();
            Loaded=Clone(G.Session.Data());
            ActionsDone=true;
            return {};
        }
        if(!Applied){
            if(Step==0) Layout(0);
            if(!Need(WFWorkbay594::SetDistributionCabinet(R.GetWorld(),Step%2!=0),TEXT("21 matched cabinet components; private visual swap")))return Result(false);
            Name=Step<2?TEXT("aisle-"):TEXT("service-");
            Name+=Step%2?TEXT("new"):TEXT("stock");
            Applied=true;
            Warm=0;
        }
        R.Cabin->Apply(G,0,R.Ship->GetExtension());
        R.RefreshInput();
        const FTransform Ship=R.Ship->GetActorTransform();
        const FVector Local=Step<2?FVector(-200,30,166):FVector(-780,0,168);
        const FRotator Angle=Step<2?FRotator(-2.7261769,-176.0995062,0):(FVector(-952,0,140)-Local).Rotation();
        Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Local),Ship.TransformRotation(Angle.Quaternion()));
        Pilot.Camera->SetFieldOfView(76);
        if(++Warm<90) return {};
        if(!Pending){
            ShotPath=Directory/(Name+TEXT(".png"));
            Images.Add(V(Make({{"file",Name+TEXT(".png")},{"cameraLocal",Local.ToString()},{"rotation",Angle.ToString()},{"fov",76},{"labels",Count()}})).Data);
            FScreenshotRequest::RequestScreenshot(ShotPath,true,false);
            Pending=true;
            return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
        if(++Step==4){
            auto Final=Result(true);
            Set(Final,"normalEntry",true);
            return Final;
        }
        Applied=false;Pending=false;return {};
    }
