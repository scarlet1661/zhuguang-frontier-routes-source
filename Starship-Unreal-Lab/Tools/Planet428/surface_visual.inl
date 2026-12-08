// Fixed candidate views on real navigation; no teleporting the campaign.
Map Terminal372(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
    auto& G=*R.Game;auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;if(!HUD)return {};
    static int Step=0,Warm=0;static bool Applied=false,Pending=false;static List Images;static Map Frozen;
    const TCHAR* Names[]={TEXT("agri-far"),TEXT("agri-resident"),TEXT("agri-cap"),TEXT("agri-air"),TEXT("agri-ground"),TEXT("moon-cap"),TEXT("moon-ground")};
    const double Levels[]={400000.,400000.,400000.,20000.,0.,390000.,0.};
    const bool Moon=Step>=5,Ground=Step==4||Step==6;
    const FString Target=Moon?TEXT("mine_surface"):TEXT("agri_surface");
    const auto& Body=*WFPlanetSurface::Find(Moon?TEXT("mining_moon"):TEXT("agri_world"));
    auto End=[&](bool OK){return Make({{"passed",OK},{"samples",Images},{"testOnly",true},{"installed",false},
        {"fixedObserver",true},{"simulationAccelerated",true},{"manualHelmTest",false},{"finalState",Clone(G.Session.Data())}});};
    auto Fail=[&](const TCHAR* Why){Check(Why,false);return End(false);};
    if(!ActionsDone){
        if(Phase!=108||R.FixtureDirectory.IsEmpty())return Fail(TEXT("planet428 isolated visual fixture only"));
        if(!HUD->ClickAuditButton(TEXT("title:resume"))||!R.Stations->EnablePlanetSurfaceCandidate())return Fail(TEXT("ordinary title and planetary candidate admission"));
        Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);G.SetPresentationView(true,false);G.ClosePanel();R.RefreshInput();
        ActionsDone=true;return {};
    }
    if(!Applied){
        if(Step==0||Step==5)if(!G.ChooseDestination(Target)||!G.Travel())return Fail(TEXT("planetary destination navigation accepted"));
        bool Reached=Step==1||Step==2; // Exact same real position: baseline, resident diagnostic, physical cap.
        for(int I=0;I<32000&&!Reached&&!G.Flight.SaveFailed;++I){
            R.Simulate(.02f);
            if(WFSecurity::Phase(G.Session.Data())==TEXT("decision"))R.Execute(TEXT("encounter:escape"));
            if(WFSecurity::Phase(G.Session.Data())==TEXT("await"))R.Execute(TEXT("travel"));
            const auto Space=WFFlightSpace::Read(G);
            const double Alt=(Space.ShipSystemMetres-Body.Center).Size()-Body.RadiusMetres-WFPlanetSurface::TerrainDatumMetres;
            WFTransit::FPlan P;WFTransit::FState S0;
            const bool Arriving=G.StellarSample(P,S0)&&S0.Elapsed>P.EscapeSeconds+P.Route.Duration();
            Reached=Ground?G.Session.Dock()==Target&&R.Ship->BoardingReady():Space.Valid&&Arriving&&Alt<Levels[Step];
        }
        if(!Reached||G.Flight.SaveFailed)return Fail(TEXT("real orbital approach reaches requested height without save or clearance failure"));
        Frozen=Clone(G.Session.Data());Applied=true;Warm=0;
    }
    const auto Space=WFFlightSpace::Read(G);const auto* Frame=WFStellar::Find(Space.FrameId);
    if(!Space.Valid||!Frame)return Fail(TEXT("valid astronomical camera frame"));
    const auto Q=G.NavigationRotation();
    auto Direction=[&](FVector3d D){return Q.Inverse().RotateVector(FVector(-D.Dot(Frame->Frame.Back),D.Dot(Frame->Frame.Right),D.Dot(Frame->Frame.Up)));};
    const auto Up=Direction((Space.ShipSystemMetres-Body.Center).GetSafeNormal());
    auto Forward=Direction(-WFStellar::Find(Target)->Frame.Back);Forward=(Forward-Up*Forward.Dot(Up)).GetSafeNormal();
    const FVector Eye=Ground?Forward*(-3000.)+Up*1500.:Up*1500.-Forward*10000.+Up.Cross(Forward)*6000.;
    const auto Rotation=(Forward-Up*(Ground?.18:.7)).Rotation();
    Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Rotation);Pilot.Camera->SetFieldOfView(76);
    PC->PlayerCameraManager->UpdateCamera(0);R.Stations->UpdateFlightSpace(G);
    if(Step<=1){WFFlightSpace::FSnapshot Hidden;R.Stations->PlanetSurfaceCandidate()->Apply(Hidden,Q,-1.65);}
    List Mips;
    for(const TCHAR* Name:{TEXT("agri_world_albedo"),TEXT("agri_world_clouds"),TEXT("agri_world_night"),TEXT("mining_moon_albedo")}){
        auto T=LoadObject<UTexture2D>(nullptr,*(FString(TEXT("/Game/World261/R9aa674b2/Textures/T_W01_"))+Name));
        if(!T)return Fail(TEXT("frozen planetary atlas exists"));
        if(Step>=1)T->SetForceMipLevelsToBeResident(10.);
        Mips.Add(V(Make({{"name",FString(Name)},{"resident",T->GetNumResidentMips()},{"total",T->GetNumMips()}})).Data);
    }
    // Warm presentation independently of the frozen campaign. Otherwise a
    // quantum-exit one-shot remains artificially stuck on every comparison.
    R.UpdateFlightVisuals(1.f/30.f);
    if(!Equal(V(Frozen).Data,V(G.Session.Data()).Data))return Fail(TEXT("render warmup leaves synthetic campaign unchanged"));
    if(++Warm<90)return {};
    const auto Terrain=R.Stations->PlanetSurfaceCandidate()->Inspect();
    const double Alt=(Space.ShipSystemMetres-Body.Center).Size()-Body.RadiusMetres-WFPlanetSurface::TerrainDatumMetres;
    if(Step>=2&&Alt<400000.&&!B(Terrain,"visible"))return Fail(TEXT("depth-writing terrain and cooked atlas present"));
    if(!Pending){
        Images.Add(V(Make({{"file",FString(Names[Step])+TEXT(".png")},{"body",Body.Id},{"heightMetres",Alt},
            {"camera",Eye.ToString()},{"rotation",Rotation.ToString()},{"fov",76},{"terrain",Terrain},
            {"analyticReferenceOnly",Step<=1},{"forcedResidencyDiagnostic",Step>=1},{"mips",Mips},{"state",Clone(G.Session.Data())}})).Data);
        ShotPath=Directory/(FString(Names[Step])+TEXT(".png"));FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Pending=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){if(Warm<300)return {};return Fail(TEXT("candidate screenshot completion"));}
    if(++Step==7)return End(true);Applied=Pending=false;return {};
}
