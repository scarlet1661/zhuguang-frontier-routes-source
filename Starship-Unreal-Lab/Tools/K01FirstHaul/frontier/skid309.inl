    // The Kestrel sells a numbered cell from the far end of the manifest.
    // Use its address on the skid, not its rank amongst the remaining cases.
    // Load the four feet before stacking. An emptied foot cannot support a box.
    TArray<int32> Skid;
    if(SpreadFour && Cells.Num()<=(Upper?4:8)){
        for(int32 K=0;K<Cells.Num();++K){
            if(!Cells[K]->Values.Num())continue;
            if(S(Cells[K],"role")!=TEXT("trade")){Skid.Empty();break;}
            const int32 FromEnd=Cells.Num()-1-K;
            const bool Supported=FromEnd>=4 && Cells[K+4]->Values.Num()>0;
            Skid.Add(FromEnd%4+(Supported?4:0));
        }
    }
