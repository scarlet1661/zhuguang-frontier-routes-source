"""Read the existing two white marks as a question about measured echo.
Only expose a core after it is kept. No dispatch, chart, price, journal or save mutation.
"""

def install(change, read, unit):
    marker = 'void FieldDesk298(TSharedRef<SVerticalBox> mid,TSharedRef<SVerticalBox> right){'
    change('Workbench298.inl',
           (marker, unit('paired445.inl')+'\n'+unit('echo445.inl')+'\n'+marker),
           ('''    }else{
        Kicker(mid,north?TEXT("第二张底片   /   疑似夹层"):b.Index?TEXT("中继原图   /   同亮度"):TEXT("旧矿工的说法   /   待核"));
        Topic(mid,north?TEXT("A07 和 C00 性状相近？"):TEXT("B03 和 E04 是同种料？"),29);''',
            '''    }else if(!north){
        const FWhiteLine445 white445(b,privateLog);
        EchoCard445(mid,white445,b.Index>0);
        if(status)Row298(mid,last.Office?TEXT("船上留档"):TEXT("未交报告"),reportText(status),WFBenchColor::Good);
        if(!white445.Archive&&!white445.Report&&white445.Match())Kicker(mid,b.Ready?TEXT("本批读片中"):TEXT("本批性状待测"));
        Row298(mid,TEXT("北辰公报"),chart.News.evidence()?reportText(chart.News.evidence()):TEXT("尚无结论"));
        if(!n&&white445.Archive&&belt){
            const bool spent445=lot.Last[1]>=ZGAssay::lease(now)||lot.Last[3]>=ZGAssay::lease(now);
            Kicker(mid,spent445?TEXT("下层可复测"):TEXT("新层可复测"));
        }
    }else{
        Kicker(mid,TEXT("第二张底片   /   疑似夹层"));
        Topic(mid,TEXT("A07 和 C00 性状相近？"),29);'''),
           ('''            if(b.Journal)goal(2,TEXT("往期"));''',
            '''            const bool known445=WFEconomy::Observation(e,false).Own.evidence()!=0;
            BenchAction(TEXT("field:white"),known445?TEXT("复测白线   B03 / E04"):TEXT("砾环短讯   两道白线"),[this](){OpenEcho445();});
            if(b.Journal)goal(2,TEXT("往期"));'''),
           ('''        if(n||fresh)FoldKey(mid,TEXT("sample"),TEXT("检测值"));''',
            '''        if(n||fresh)FoldKey(mid,TEXT("sample"),TEXT("检测值"));
        if(!fresh&&((n==1&&FWhiteLine445::Index(b.One.Rock)>=0)||ZGAtlas::legend(b.One,b.Two,false))){
            const FString follow445=n==1?(b.One.Rock==1?TEXT("另一道白线   E04"):TEXT("另一道白线   B03")):TEXT("对照两道白线");
            mid->AddSlot().AutoHeight().Padding(0,4)[BenchButton(TEXT("field:other"),follow445,[this](){OpenEcho445();},true,false,false)];
        }'''),
           ('''        TFunction<void(int)> choose;
        if(!c.waiting())choose=[this,rock,face]''',
            '''        if(held371==1&&FWhiteLine445::Index(rock)>=0&&FWhiteLine445::Index(box371.One.Rock)>=0&&rock!=box371.One.Rock){
            const auto& other445=box371.One;
            const int prior445=SA::response(ZGStrata::body(other445));
            const auto ref445=FString::Printf(TEXT("白线   %s 回波 %d"),UTF8_TO_TCHAR(SA::Sites[other445.Rock].Id),prior445);
            BenchAction(TEXT("bore:white"),ref445,[this](){OpenEcho445();});
        }
        TFunction<void(int)> choose;
        if(!c.waiting())choose=[this,rock,face]'''))
