    if(Row==1){
        // Baffle carries the jamb, dark status lens, rear shutter and rails.
        // Never activate or advertise the two unassigned inspection bays.
        const FName Names[Count]={TEXT("Seal"),TEXT("HardSteel"),TEXT("Primer"),TEXT("Porcelain"),
            TEXT("Edge"),TEXT("Mark"),TEXT("Glass"),TEXT("Lamp"),TEXT("Frost")};
        Crown Turntable(M);
        for(const TCHAR* PieceName:{TEXT("Baffle"),TEXT("Left"),TEXT("Right"),TEXT("HavenDock"),TEXT("HavenHall"),TEXT("Traveller"),TEXT("Retainer")}){
            const bool bDock=FCString::Strcmp(PieceName,TEXT("HavenDock"))==0;
            const bool bPlant=FCString::Strcmp(PieceName,TEXT("Traveller"))==0||FCString::Strcmp(PieceName,TEXT("Retainer"))==0;
            const bool bExchange=bPlant||FCString::Strcmp(PieceName,TEXT("HavenHall"))==0;
            const auto MeshId=FString::Printf(TEXT("/Game/FirstHaulLocks/SM_%s.SM_%s"),PieceName,PieceName);
            UStaticMesh* Mold=LoadObject<UStaticMesh>(nullptr,*MeshId);
            if(!Mold||!Mold->GetStaticMaterials().Num())return nullptr;
            TArray<UMaterialInterface*> Palette;
            for(const auto& Slot:Mold->GetStaticMaterials()){
                int j=0;
                while(j<Count&&Slot.MaterialSlotName!=Names[j])++j;
                if(j==Count)return nullptr;
                Palette.Add(Finish[j==Frost&&!bExchange&&!bDock?Glass:j]);
            }
            for(int sector=0;sector<Crown::Works;++sector){
              if((bDock&&sector==0)||(bExchange&&sector!=0))continue;
              const double phase=2.*UE_PI*sector/double(Crown::Works);
              for(int bay=(bDock||bExchange)?0:-2;bay<=0;++bay){
                if(!sector&&bay==0&&!bExchange)continue;
                auto* CastBody=NewObject<UStaticMeshComponent>(&Owner);
                Owner.AddInstanceComponent(CastBody);
                CastBody->SetupAttachment(Base);
                CastBody->SetMobility(EComponentMobility::Movable);
                CastBody->SetStaticMesh(Mold);
                CastBody->SetCanEverAffectNavigation(false);
                CastBody->SetGenerateOverlapEvents(false);
                CastBody->SetCollisionEnabled(ECollisionEnabled::NoCollision);
                CastBody->SetCastShadow(true);
                const auto Point=bPlant?V3(/*TRACK_ZERO*/):Turntable.orbit(Daybreak::socket(bay),phase);
                CastBody->SetRelativeLocationAndRotation(AWayfarerWorld::Port(TEXT("haven"))+Point*100.,FQuat(Turntable.Axial,-phase));
                CastBody->SetVisibility(false);CastBody->SetHiddenInGame(true);
                for(int j=0;j<Palette.Num();++j)CastBody->SetMaterial(j,Palette[j]);
                CastBody->ComponentTags.Add(TEXT("ReserveLock"));
                CastBody->RegisterComponent();Parts.Add(CastBody);
              }
            }
        }
    }
