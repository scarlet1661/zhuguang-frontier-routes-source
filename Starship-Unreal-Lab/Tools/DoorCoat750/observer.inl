// Fixed photographic views in the normal game scene, with no save commands or scene overrides.
Map Surface514(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot)
{
    struct FDoorView {const TCHAR* Name; FVector Eye,Look; float Fov;};
    const FDoorView Views[]={
        {TEXT("aft"),{-974,-1005,120},{-759,-471,85},58},
        {TEXT("boarding"),{285,870,95},{160,419,89},56},
        {TEXT("vestibule"),{170,396,87},{161,290,76},98},
        {TEXT("nose"),{598,-312,-209},{405,-30,-132},54},
        {TEXT("main-gear"),{-1030,-636,-202},{-1279,-343,-119},54}
    };
    static int32 Step=0,ViewFrames=0,Painted=0;
    static bool Waiting=false,Started=false,External=false,Ticking=false,Control=false;
    static float OldFov=76;
    static FTransform OldCamera;
    static Map Loaded,Materials;
    static List Photos;
    auto& Game=*R.Game;
    auto* PC=Cast<APlayerController>(Pilot.Controller);
    auto* HUD=PC?Cast<AWayfarerClientHUD>(PC->GetHUD()):nullptr;
    if(!HUD)return {};
    auto Finish=[&](bool OK){
        if(Started){
            Pilot.SetExternal(External);Game.SetPresentationView(External,Pilot.Seated);
            Pilot.SetActorTickEnabled(Ticking);Pilot.Camera->SetWorldTransform(OldCamera);
            Pilot.Camera->SetFieldOfView(OldFov);Pilot.Camera->bUsePawnControlRotation=Control;
        }
        return Make({{"passed",OK},{"normalEntry",Started},{"samples",Photos},{"materials",Materials},
                     {"coatedMeshes",Painted},{"cameraOnly",true},{"personalSaveAccessed",false}});
    };
    if(!ActionsDone){
        if(!Check(TEXT("camera entered ordinary title and continued isolated save"),
                  Phase==108&&!R.FixtureDirectory.IsEmpty()&&HUD->ClickAuditButton(TEXT("title:resume"))))return Finish(false);
        if(!Check(TEXT("the vessel is present"),R.VesselPlayerRoot!=nullptr))return Finish(false);
        const TSet<FString> Wanted={TEXT("SM_C03_CargoDoor_Aft"),TEXT("SM_C03_AirlockStair"),TEXT("SM_C03_AirlockInnerDoor"),
            TEXT("SM_C03_Gear_Nose_DoorA"),TEXT("SM_C03_Gear_Nose_DoorB"),TEXT("SM_C03_Gear_MainLeft_DoorA"),
            TEXT("SM_C03_Gear_MainLeft_DoorB"),TEXT("SM_C03_Gear_MainRight_DoorA"),TEXT("SM_C03_Gear_MainRight_DoorB")};
        TArray<UStaticMeshComponent*> Parts;R.VesselPlayerRoot->GetOwner()->GetComponents(Parts);
        Materials=Make({});
        int32 Seen=0;
        for(auto* Component:Parts){
            UStaticMesh* Mesh=Component->GetStaticMesh();if(!Mesh||!Wanted.Contains(Mesh->GetName()))continue;
            auto* Surface=Component->GetMaterial(0);if(!Surface)return Finish(false);
            const FString Asset=Surface->GetPathName();
            Materials->SetStringField(Mesh->GetName(),Asset);
            ++Seen;if(Asset.StartsWith(TEXT("/Game/Wayfarer/DoorCoat750/MI_")))++Painted;
        }
        if(!Check(TEXT("all nine door leaves use one complete material set"),Seen==9&&(Painted==0||Painted==9)))return Finish(false);
        Loaded=Clone(Game.Session.Data());OldCamera=Pilot.Camera->GetComponentTransform();OldFov=Pilot.Camera->FieldOfView;
        External=Pilot.External;Ticking=Pilot.IsActorTickEnabled();Control=Pilot.Camera->bUsePawnControlRotation;
        Started=true;Pilot.SetExternal(true);Pilot.SetActorTickEnabled(false);
        ActionsDone=true;return {};
    }
    const auto& View=Views[Step];
    const FTransform Root=R.VesselPlayerRoot->GetComponentTransform();
    const FVector Eye=Root.TransformPosition(View.Eye),Aim=Root.TransformPosition(View.Look);
    const FRotator Direction=(Aim-Eye).Rotation();
    Pilot.SetExternal(true);Game.SetPresentationView(true,false);
    Pilot.Camera->bUsePawnControlRotation=false;Pilot.Camera->SetWorldLocationAndRotation(Eye,Direction);
    Pilot.Camera->SetFieldOfView(View.Fov);PC->PlayerCameraManager->UpdateCamera(0);
    if(++ViewFrames<90)return {};
    if(!Waiting){
        if(!Check(TEXT("photography kept the isolated campaign unchanged"),Equal(V(Loaded).Data,V(Game.Session.Data()).Data)))return Finish(false);
        const FString File=FString(View.Name)+TEXT(".png");
        Photos.Add(V(Make({{"file",File},{"camera",Eye.ToString()},{"rotation",Direction.ToString()},{"fov",double(View.Fov)}})).Data);
        ShotPath=Directory/File;FScreenshotRequest::RequestScreenshot(ShotPath,true,false);Waiting=true;return {};
    }
    if(IFileManager::Get().FileSize(*ShotPath)<=1024){
        if(ViewFrames<300)return {};
        Check(TEXT("camera produced frame"),false);return Finish(false);
    }
    if(++Step==UE_ARRAY_COUNT(Views))return Finish(true);
    ViewFrames=0;Waiting=false;return {};
}
