// A moving load must keep the same footprint as its quote. Leave its
        // vacant seats in place on a trading pallet. Identical older goods
        // were packed from the end, so match those before the new ones.
        bool Addressed=!CustomRig;
        for(const auto& Cell:Full.Contents)
            if(Cell->Values.Num() && S(Cell,"role")!=TEXT("trade"))Addressed=false;
        if(Addressed){
            for(int32 K=0;K<Full.Contents.Num();++K)Changed.Add(Make());
            for(int32 K=Full.Contents.Num()-1;K>=0;--K){
                const auto& Cell=Full.Contents[K];
                if(!Cell->Values.Num())continue;
                const int32 Found=Remaining.IndexOfByPredicate([&](const Map& C){return Equal(V(C).Data,V(Cell).Data);});
                if(Found>=0)Remaining.RemoveAt(Found);
                else Changed[K]=Cell;
            }
        }else
