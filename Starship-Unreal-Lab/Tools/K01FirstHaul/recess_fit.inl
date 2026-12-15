    // Keep the original articulated actors. Exchange the two grips, hinge
    // caps, stationary track ends, slippers and two moving tongues together.
    {
        auto Remount=[&](int32 Id,const TCHAR* Name)
        {
            const auto Part=FString::Printf(TEXT("part_%05d"),Id);
            auto* MovingPiece=Actors.FindRef(Part);
            auto* Skin=MovingPiece?Cast<UStaticMeshComponent>(MovingPiece->GetRootComponent()):nullptr;
            auto* Shape=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/FirstHaulRecess/"))+Name+TEXT(".")+Name));
            auto* Finish=Skin?Skin->GetMaterial(0):nullptr;
            if(!Skin||!Shape||!Finish||!Skin->SetStaticMesh(Shape))return false;
            Skin->SetMaterial(0,Finish);
            return true;
        };
        for(int32 Id:{345,365,426,446,449,452,584,587,590,593,682,685})
        {
            const auto Key=FString::Printf(TEXT("SM_Recess_%05d"),Id);
            if(!Remount(Id,*Key))return false;
        }
    }