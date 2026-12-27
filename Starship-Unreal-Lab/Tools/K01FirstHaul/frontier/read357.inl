if(!Authorized&&!CabinConfigured&&Runtime->Cabin&&
            Runtime->Cabin->ScreenPoint(Target,Bench.ReadTarget)){
            Bench.Reading=true;
            Bench.ReadSeconds+=Dt;
            Bench.Pan=(Target==TEXT("cargo")?7.:4.)*Bench.Observe*
                FMath::Sin(2.*PI*Bench.ReadSeconds/2.4);
        }