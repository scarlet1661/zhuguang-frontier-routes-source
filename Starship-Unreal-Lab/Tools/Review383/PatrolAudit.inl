// Copied only into the isolated Shipping audit host by flight_audit.py.
Map Patch323(AWayfarerGameRuntime& R, AWayfarerCharacter& Pilot)
{
    using namespace WFPursuit;
    static int Shot=0, Warm=0;
    static bool Started=false, Pending=false, Posed=false, Dispatched=false, Authorized=false;
    static double Arrived=-1.;
    static FString SaveBefore;
    static List Samples;
    auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* Hud=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!Hud)return {};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return Make({{"passed",false},{"samples",Samples}});};
    if(!Started){
        if(!FFileHelper::LoadFileToString(SaveBefore,*R.Save->Path())||!Hud->ClickAuditButton(TEXT("title:practice:start"))||
           !Hud->ClickAuditButton(TEXT("practice:limp"))||!Hud->ClickAuditButton(TEXT("practice:patch")))return Fail(TEXT("enter drive repair exercise"));
        Started=true;return {};
    }
    auto& P=R.PursuitPractice.GetValue();
    auto& V=*R.FlightVisuals;
    // Each comparison holds the same gameplay tick. D is a duplicate C frame with gain forced to zero.
    const TCHAR* Styles[]={TEXT("A"),TEXT("B"),TEXT("C"),TEXT("D")};
    const TCHAR* Views[]={TEXT("seat"),TEXT("chase"),TEXT("stock")};
    const double Times[]={17.60,25.10,46.70,50.};
    const int Epoch=Shot/12,View=(Shot/4)%3,Style=Shot%4;
    if(Epoch>=4){
        FString After;
        if(P.Run.Result!=EResult::Patrol||!FFileHelper::LoadFileToString(After,*R.Save->Path())||After!=SaveBefore)return Fail(TEXT("arrival or isolated save"));
        const double Arrival=P.Elapsed;
        if(!Hud->ClickAuditButton(TEXT("practice:back"))||R.PursuitPractice.IsSet()||R.DrillEngineer)
            return Fail(TEXT("leave practice through UI and restore campaign"));
        if(!FFileHelper::LoadFileToString(After,*R.Save->Path())||After!=SaveBefore||
           !Hud->ClickAuditButton(TEXT("title:resume")))return Fail(TEXT("campaign unchanged and real resume"));
        return Make({{"passed",true},{"arrival",Arrival},{"samples",Samples},{"campaignRestored",true}});
    }
    // Keep all near and arrival views of C, only one reference for the stock view.
    if((Epoch>=2&&Style!=2)||(View==2&&Style!=2)){++Shot;return {};}
    if(!Posed){
        for(int I=0;I<2600&&P.Elapsed+.009<Times[Epoch]&&P.Run.Result==EResult::Pursuing;++I){
            R.Simulate(.02f);
            if(!Dispatched&&P.Run.TwinDrive->FirstShot==EResult::HullHit){
                if(!Hud->ClickAuditButton(TEXT("practice:balance"))||!Hud->ClickAuditButton(TEXT("patch:dispatch")))return Fail(TEXT("dispatch and balance on hit"));
                Dispatched=true;
            }
            if(Arrived<0.&&P.Patch->Stage==EPatchStage::Permission)Arrived=P.Elapsed;
            if(!Authorized&&Arrived>=0.&&P.Elapsed+.001>=Arrived+.8){
                // Panel is visited exactly as in the stock exercise before returning to flight.
                if(!Hud->ClickAuditButton(TEXT("patch:view"))||!Hud->ClickAuditButton(TEXT("patch:authorize"))||!Hud->ClickAuditButton(TEXT("patch:view")))return Fail(TEXT("authorize at workbench"));
                Authorized=true;
            }
        }
        if(!P.Field.Patrol.IsSet()||(Epoch<3&&FMath::Abs(P.Elapsed-Times[Epoch])>.03))return Fail(TEXT("sample real trajectory"));
        V.SampleStyle=Style;V.SampleView=View;
        R.UpdatePursuitPractice(0,FVector3f::ZeroVector,0);
        PC->PlayerCameraManager->UpdateCamera(0);
        int Width=0,Height=0;PC->GetViewportSize(Width,Height);
        const FVector Center=P.Field.Patrol.GetValue(),Ship=P.Run.Hauler.Position;
        const double Radius=P.Field.PatrolRadius;
        const FVector Offsets[]={FVector(0,-Radius,0),FVector(0,Radius,0),FVector(0,0,Radius)};
        List Lights;
        for(int I=0;I<(Style<2?2:3);++I){
            auto* C=V.SampleBuoy(4+I);
            if(!C||!C->IsVisible()||C->GetCollisionEnabled()!=ECollisionEnabled::NoCollision)return Fail(TEXT("active reference mesh"));
            const FVector Pos=C->GetComponentLocation(),Expected=P.Heading.Quaternion().UnrotateVector(100.*(Center+Offsets[I]-Ship));
            if(!Pos.Equals(Expected,.05))return Fail(TEXT("reference frame mismatch"));
            FVector2D XY(-9999,-9999);const bool Front=PC->ProjectWorldLocationToScreen(Pos,XY);
            const FVector Eye=PC->PlayerCameraManager->GetCameraLocation();
            const double Range=FVector::Dist(Pos,Eye);
            const double CmPerPixel=2*Range*FMath::Tan(FMath::DegreesToRadians(.5*V.SampleFov))/Width;
            Lights.Add(WFData::V(Make({{"x",XY.X},{"y",XY.Y},{"front",Front},{"rangeM",Range*.01},{"lod",V.SampleLOD(4+I)},{"meshCardPx",400*C->GetComponentScale().X/CmPerPixel}})).Data);
        }
        ShotPath=Directory/FString::Printf(TEXT("patrol-%d-%s-%s.png"),Epoch,Views[View],Styles[Style]);
        Samples.Add(WFData::V(Make({{"file",FPaths::GetCleanFilename(ShotPath)},{"clock",P.Elapsed},{"boundaryMetres",FVector::Dist(Ship,Center)-Radius},
            {"fov",V.SampleFov},{"width",Width},{"height",Height},{"lights",Lights},{"arrived",P.Run.Result==EResult::Patrol}})).Data);
        Pending=false;Warm=0;Posed=true;
    }
    if(!Pending&&++Warm>=14){FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;Warm=0;}
    else if(Pending&&IFileManager::Get().FileSize(*ShotPath)>1024){++Shot;Pending=Posed=false;}
    else if(Pending&&++Warm>260)return Fail(TEXT("screenshot timeout"));
    return {};
}
