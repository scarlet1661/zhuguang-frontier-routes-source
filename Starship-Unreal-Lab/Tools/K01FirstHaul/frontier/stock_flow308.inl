// A trade, a yard requisition and a fabrication draw all affect the
        // very same rack. Never repack the rest of the hold by catalogue order
        // when a customer buys one more lot after a non-trading operation.
        const auto Entry=V->AsObject();
        const auto Kind=S(Entry,"kind");
        const int32 Qty=I(Entry,"qty");
        FString Good;
        int32 Change=0;
        if(Kind==TEXT("buy")||Kind==TEXT("sell")||Kind==TEXT("assay_work")){
            Good=S(Entry,"good");
            Change=(Kind==TEXT("sell")||(Kind==TEXT("assay_work")&&B(Entry,"out")))?-Qty:Qty;
        }else if(Kind==TEXT("processing_start")){
            Good=TEXT("ore");Change=-I(Entry,"input_units");
        }else if(Kind==TEXT("module_start")){
            Good=TEXT("parts");Change=-I(Entry,"input_units");
        }else if(Kind==TEXT("processing_collect")||Kind==TEXT("shipyard_return")){
            Good=TEXT("parts");Change=Qty;
        }else if(Kind==TEXT("shipyard_supply")||Kind==TEXT("ship_fit")||Kind==TEXT("relay_install")){
            Good=TEXT("parts");Change=-Qty;
        }else continue;
        for(int32 J=0;J<Change;++J){
            const int32 Empty=Slots.IndexOfByKey(TEXT(""));
            if(Empty==INDEX_NONE)Slots.Add(Good);
            else Slots[Empty]=Good;
        }
        for(int32 J=0;J>Change;--J){
            for(int32 K=Slots.Num()-1;K>=0;--K){
                if(Slots[K]==Good){Slots[K].Empty();break;}
            }
        }
