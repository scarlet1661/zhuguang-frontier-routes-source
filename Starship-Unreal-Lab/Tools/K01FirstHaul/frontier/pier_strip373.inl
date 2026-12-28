    if(!Pursuit404){
        int32 Other373=0;
        const auto Text373=WFLane::PierBrief373(Other373);
        if(!Text373.IsEmpty()){
            auto Tips373=SNew(SHorizontalBox);
            Tips373->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(9,0)
                [WatchLabel(Text373,19,WFBenchColor::Text)];
            if(Other373&& !G.Session.ReadOnly){
                const int32 From373=WFLane::HomeBay297()+1;
                Tips373->AddSlot().AutoWidth()[BenchButton(TEXT("haven:divert"),
                    FString::Printf(TEXT("改降 %02d  ·  空闲"),Other373),
                    [From373,Other373](){WFLane::Divert373(From373,Other373);},true,false,true)];
            }
            Frame->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(32,84,0,0)
                [NavEdge(Tips373,WFBenchColor::ELeaf::Strip,FMargin(6,6))];
        }
    }