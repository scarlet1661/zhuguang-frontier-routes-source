    // Belly fairings. Preserve the production pivots, four straps, fixed
    // saddle and contact shapes. Retired faces have open backs.
    {
        auto Remount=[&](int32 Id,const TCHAR* Name)
        {
            const auto Part=FString::Printf(TEXT("part_%05d"),Id);
            auto* ApronPiece=Actors.FindRef(Part);
            auto* Skin=ApronPiece?Cast<UStaticMeshComponent>(ApronPiece->GetRootComponent()):nullptr;
            auto* Shape=LoadObject<UStaticMesh>(nullptr,*(FString(TEXT("/Game/FirstHaulSkirt/"))+Name+TEXT(".")+Name));
            auto* Finish=Skin?Skin->GetMaterial(0):nullptr;
            if(!Skin||!Shape||!Finish||!Skin->SetStaticMesh(Shape))return false;
            Skin->SetMaterial(0,Finish);
            return true;
        };
        if(!Remount(695,TEXT("SM_Skirt_Forward"))||!Remount(710,TEXT("SM_Skirt_Aft")))return false;
        for(int32 Id:{690,691,692,693,694,698,699,705,706,707,708,709,713,714})
        {
            auto* ApronPiece=Actors.FindRef(FString::Printf(TEXT("part_%05d"),Id));
            auto* OldPanel=ApronPiece?Cast<UStaticMeshComponent>(ApronPiece->GetRootComponent()):nullptr;
            if(!OldPanel)return false;
            OldPanel->SetVisibility(false);
        }
    }
