        auto compare=SNew(SHorizontalBox);
        auto amount=[](int fixed)->FString{
            if(!fixed)return TEXT("0 U");
            FString s=FString::Printf(TEXT("%d.%04d"),fixed/10000,fixed%10000);
            while(s.EndsWith(TEXT("0")))s.LeftChopInline(1);
            if(s.EndsWith(TEXT(".")))s.LeftChopInline(1);
            return s+TEXT(" U");
        };
        auto column=[&](const FDrillBid347& bid,bool narrow){
            auto body=SNew(SVerticalBox);
            const auto text=narrow==AssayPick?WFBenchColor::Text:WFBenchColor::Secondary;
            auto pair=[&](const FString& left,const FString& right,FLinearColor ink){
                auto row=SNew(SHorizontalBox);
                row->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(left,17,WFBenchColor::Secondary)];
                row->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(right,19,ink)];
                body->AddSlot().AutoHeight().Padding(0,1)[row];
            };
            pair(FString::Printf(TEXT("%d s   %.1f%%"),bid.Seconds,double(bid.Metal)/bid.Units/100.),
                 FString::Printf(TEXT("%d U"),bid.Units),bid.Room?text:WFBenchColor::Loss);
            auto seam=SNew(SHorizontalBox);
            seam->AddSlot().FillWidth(float(bid.Metal)/10000.f)[GaugeRail(0,5,WFBenchColor::Good)];
            if(bid.Discarded>0)seam->AddSlot().FillWidth(float(bid.Discarded)/10000.f)[GaugeRail(0,5,WFBenchColor::Amber)];
            body->AddSlot().AutoHeight().Padding(0,5)[seam];
            pair(TEXT("留存金属"),amount(bid.Metal),text);
            pair(TEXT("弃去金属"),amount(bid.Discarded),bid.Discarded?WFBenchColor::Amber:WFBenchColor::Secondary);
            compare->AddSlot().FillWidth(1).Padding(narrow?12:0,0,narrow?0:12,0)[body];
        };
        column(whole,false);
        column(picked,true);
        Right->AddSlot().AutoHeight()[compare];
