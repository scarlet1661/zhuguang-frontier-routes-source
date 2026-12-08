    if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerDistribution725"))){
        if(!ActionsDone){
            if(!Need(HUD->ClickAuditButton(TEXT("title:resume")),TEXT("normal entry to the bunk wall")))return Result(false);
            if(Pilot.Seated)Pilot.ToggleSeat();
            Pilot.SetExternal(false);Pilot.SetActorTickEnabled(false);G.SetPresentationView(false,false);
            R.RefreshInput();Loaded=Clone(G.Session.Data());ActionsDone=true;return {};
        }
        R.Cabin->Apply(G,0,R.VesselBoardingExtension());
        const FVector Eye=Step==0?FVector(0,15,160):FVector(122,-125,151);
        const FVector Aim=Step==0?FVector(210,-234,98):FVector(220,-296,129);
        const double Fov=Step==0?76.:65.;
        const auto Ship=R.Ship->GetActorTransform();
        const FRotator Angle=Ship.TransformRotation((Aim-Eye).Rotation().Quaternion()).Rotator();
        Pilot.SetActorLocation(Ship.TransformPosition(Eye-FVector(0,0,65)),false);
        PC->SetControlRotation(Angle);Pilot.Camera->bUsePawnControlRotation=false;
        Pilot.Camera->SetWorldLocationAndRotation(Ship.TransformPosition(Eye),Angle);Pilot.Camera->SetFieldOfView(Fov);
        R.RefreshInput();
        if(++Warm<150)return {};
        if(!Pending){
            Map PolygonCounts=Make({});
            FString Fabric;
            for(TActorIterator<AActor> It(R.GetWorld());It;++It)for(const TCHAR* Tag:{TEXT("part_00152"),TEXT("part_00153"),TEXT("part_00154"),TEXT("part_00155")}){
                if(!It->ActorHasTag(FName(Tag)))continue;
                auto* C=Cast<UStaticMeshComponent>(It->GetRootComponent());
                if(!C||!C->IsVisible()||!C->GetStaticMesh()||!C->GetStaticMesh()->GetRenderData())continue;
                PolygonCounts->SetNumberField(Tag,C->GetStaticMesh()->GetRenderData()->LODResources[0].GetNumTriangles());
                if(FCString::Strcmp(Tag,TEXT("part_00153"))==0)Fabric=GetNameSafe(C->GetMaterial(0));
            }
            if(!Need(PolygonCounts->Values.Num()==4&&!Fabric.IsEmpty(),TEXT("four visible mounted bunk wall parts")))return Result(false);
            Name=Step==0?TEXT("aisle.png"):TEXT("backrest-near.png");
            Images.Add(V(Make({{"file",Name},{"cameraLocal",Eye.ToString()},{"targetLocal",Aim.ToString()},{"fov",Fov},{"partTriangles",PolygonCounts},{"fabric",Fabric}})).Data);
            ShotPath=Directory/Name;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
        }
        if(IFileManager::Get().FileSize(*ShotPath)<=1024)return {};
        if(++Step==2){auto M=Result(true);Set(M,"normalEntry",true);Set(M,"wallComparison",true);Set(M,"syntheticCargoLayout",false);return M;}
        Pending=false;Warm=0;return {};
    }
