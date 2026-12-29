        // Unstaffed apron. The same footprint as the existing surface freight desk;
        // its screen, footpath and perimeter all move with this pad, not the ship.
        if(Kind==1||Kind==2){
            auto Hardware404=[&](const TCHAR* Asset,FVector At){
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,Asset);
                if(!Mesh)return false;
                auto* Part=NewObject<UStaticMeshComponent>(this);AddInstanceComponent(Part);
                Part->SetMobility(EComponentMobility::Movable);Part->SetupAttachment(Pad);
                Part->SetStaticMesh(Mesh);Part->SetRelativeLocation(At+FVector(0,0,190));
                Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                Part->SetGenerateOverlapEvents(false);Part->SetCanEverAffectNavigation(false);
                Part->ComponentTags.Add(TEXT("Apron404"));Part->RegisterComponent();return true;
            };
            if(!Hardware404(TEXT("/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Meshes/SM_AGP005B_Fence.SM_AGP005B_Fence"),FVector::ZeroVector)||
               !Hardware404(TEXT("/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Meshes/SM_AGP005B_ServiceDesk.SM_AGP005B_ServiceDesk"),FVector(520,1200,-165.5))||
               !Hardware404(TEXT("/Game/Wayfarer/Runtime/SurfacePorts162/AGP005B/Meshes/SM_AGP005B_WalkGuide.SM_AGP005B_WalkGuide"),FVector::ZeroVector))return false;
            auto Stop404=[&](FVector At,FVector Half){
                auto* Stop=NewObject<UBoxComponent>(this);AddInstanceComponent(Stop);
                Stop->SetMobility(EComponentMobility::Movable);Stop->SetupAttachment(Pad);
                Stop->SetRelativeLocation(At+FVector(0,0,190));Stop->SetBoxExtent(Half);
                Stop->SetCollisionProfileName(TEXT("BlockAll"));Stop->SetCollisionObjectType(ECC_WorldStatic);
                Stop->SetGenerateOverlapEvents(false);Stop->SetCanEverAffectNavigation(false);
                Stop->ComponentTags.Add(TEXT("Apron404"));Stop->RegisterComponent();
            };
            Stop404(FVector(520,1200,-70),FVector(35,40,95));
            for(int Direction404:{-1,1}){
                Stop404(FVector(Direction404*7000,0,-65),FVector(25,6000,100));
                Stop404(FVector(0,Direction404*6000,-65),FVector(7000,25,100));
            }
        }
