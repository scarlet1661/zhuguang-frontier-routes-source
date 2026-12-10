            if(D->HasField(TEXT("cargoMount"))){
                const Map CM=M(D,"cargoMount");
                double SlotValue=-1;
                const FString Rule=CM.IsValid()?S(CM,"rule"):FString();
                if(!CM.IsValid() || !CM->TryGetNumberField(TEXT("slot"),SlotValue) ||
                   !(SlotValue==0 || SlotValue==1 || SlotValue==3) ||
                   !(Rule==TEXT("pallet_present") || Rule==TEXT("fore_row_low") || Rule==TEXT("fore_row_high") ||
                     Rule==TEXT("aft_row_low") || Rule==TEXT("aft_row_high")) ||
                   !A(D,"instances").IsEmpty() || !Follow.IsEmpty())
                    Status.MissingAssets.Add(AssetPath+TEXT(":invalid_cargoMount"));
            }
