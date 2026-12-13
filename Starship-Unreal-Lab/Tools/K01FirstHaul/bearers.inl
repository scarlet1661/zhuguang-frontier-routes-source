auto LoadPress=[](const TCHAR* Leaf){
            return LoadObject<UStaticMesh>(nullptr,*FString::Printf(TEXT("/Game/FirstHaulRails/%s.%s"),Leaf,Leaf));
        };
        auto* Stand=LoadPress(TEXT("SM_Bearer"));
        auto* Wing=LoadPress(TEXT("SM_TopShelf"));
        auto* LongBoard=LoadPress(TEXT("SM_Register8"));
        auto* ShortBoard=LoadPress(TEXT("SM_Register4"));
        for(auto* Mold:{Stand,Wing,LongBoard,ShortBoard}){
            if(!Mold||!Mold->GetMaterial(0)||Mold->GetMaterial(0)->GetName()!=TEXT("M_Bearer")){
                UE_LOG(LogTemp,Error,TEXT("Cargo rail artwork is missing"));
                return false;
            }
        }
        int Seated[5]={},StripCount[5]={},Replaced[5]={};
        for(auto& Item:Items){
            if(Item.Group<0||Item.Bay<0||Item.Bay>=5||Item.Contact||
                Pivots[Item.Group].Role!=0||S(Item.Data,"kind")!=TEXT("visual"))continue;
            const FString K=S(Item.Data,"name");
            if(!(K.StartsWith(TEXT("SupportBed"))||K.StartsWith(TEXT("GuideRail"))||
                 K.StartsWith(TEXT("LatchBody"))||K.StartsWith(TEXT("WearStrip"))||
                 K.StartsWith(TEXT("AlignmentMark"))||K==TEXT("BackStop")||K==TEXT("CapacityPlate")))continue;
            const int Bay=Item.Bay;
            const FString Id=S(Item.Data,"id");
            auto* Old=Item.Part.Get();
            if(!Old||Pivots[Item.Group].Index!=Bay)return false;
            const bool High=Bay==2||Bay==4;
            const double X0=Bay==3?-580.:-380.;
            const double Y0=(Bay==1||Bay==4?1.:-1.)*(High?216.:222.);
            UStaticMeshComponent* NewRail=nullptr;
            if(K==TEXT("SupportBed2")){
                NewRail=Dress(High?Wing:Stand,FVector(X0,Y0,High?188.5:23.),Y0>0?180.:0.,true);
                ++Seated[Bay];
            }else if(K==TEXT("CapacityPlate")){
                NewRail=Dress(High?ShortBoard:LongBoard,FVector(X0+72.,Y0,High?151.5:23.),0.,true);
                ++StripCount[Bay];
            }
            if(NewRail){
                Old->SetVisibility(false);
                Old->SetHiddenInGame(true);
                Item.Part=NewRail;
                ById.Add(Id,NewRail);
            }else HiddenLabels.Add(Id);
            ++Replaced[Bay];
        }
        for(int J=0;J<5;++J){
            if(Seated[J]!=1||StripCount[J]!=1||Replaced[J]!=15){
                UE_LOG(LogTemp,Error,TEXT("Unexpected berth %d frame %d status %d castings %d"),
                    J,Seated[J],StripCount[J],Replaced[J]);
                return false;
            }
        }
