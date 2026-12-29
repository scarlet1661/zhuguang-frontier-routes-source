        if(GateId==TEXT("haven") || GateId==TEXT("relay") || GateId==TEXT("meadow")){
            const auto& Place403=*Runtime->Stations;
            const bool Home403=GateId==TEXT("haven"),Food403=GateId==TEXT("meadow");
            auto* Barrier403=(Home403?Place403.YardRail:Food403?Place403.CropRail:Place403.ApronRail).Get();
            Eye->SetNumberField(TEXT("home403"),WFLane::HomeBay297()+1);
            Eye->SetNumberField(TEXT("guard403"),Barrier403?Barrier403->GetRelativeLocation().Z:-999.);
            Eye->SetNumberField(TEXT("gate403"),Home403?Place403.YardPass:Food403?Place403.CropPass[0]:Place403.PassageFraction);
            if(Food403)Eye->SetNumberField(TEXT("far403"),Place403.CropPass[1]);
            const auto& Pair403=Home403?Place403.YardLeaves:Food403?Place403.CropLeaves:Place403.PassLeaves;
            for(int32 J403=0;J403<4 && J403<Pair403.Num();++J403)
                if(auto* Panel403=Pair403[J403].Get())Eye->SetNumberField(FString::Printf(TEXT("slide403_%d"),J403),Panel403->GetRelativeLocation().Y);
        }
