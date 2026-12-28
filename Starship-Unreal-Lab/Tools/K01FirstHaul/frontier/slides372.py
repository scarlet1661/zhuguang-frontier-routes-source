"""T0065. Same plate, clock and receipts at the shelf, scope and two desk tabs."""
def install(change,read,unit):
    tick=unit('slide_clock372.inl').strip()
    mark='inline int count(const Notes& b){return int(listed(b.One))+int(listed(b.Two));}'
    change('Economy.h',
        ('    Memo Entries[6];','    Memo Entries[6];\n    int SlideUS=0;'),
        (mark,mark+'\n'+tick),
        ('int At=0,PlaceId=Unknown,Lab=0,Online=0,Money=0;Core Pick;',
         'int At=0,PlaceId=Unknown,Lab=0,Online=0,Money=0;Core Pick;int Micro=0;'),
        ('if(n!=2)return Pair;\n        if(!c.Lab)return Fitted;',
         'if(n!=2)return Pair;\n        if(c.Micro<0||c.Micro>=Micros372)return Busy;\n        if(!c.Lab)return Fitted;'),
        ('b.Ready=at+TestSeconds;', 'b.Ready=at+TestSeconds;b.SlideUS=c.Micro;'),
        ('if(at<b.Ready)return Wait;\n            b.Result=verdict(b.One,b.Two);b.Ready=0;',
         'if(remaining372(b,at,c.Micro))return Wait;\n            b.Result=verdict(b.One,b.Two);b.Ready=0;b.SlideUS=0;'))
    change('Economy.cpp',
        ('for(const auto& m:b.Entries)Add(j,"pairs",Make({',
         'if(b.SlideUS)Set(j,"slide_us",b.SlideUS);\n    for(const auto& m:b.Entries)Add(j,"pairs",Make({'),
        ('b.Ready=I(j,"ready");\n    b.Result=', 'b.Ready=I(j,"ready");\n    b.SlideUS=I(j,"slide_us");\n    b.Result='),
        ('static int record(const Map& e,int op,int at,int wallet,Map& receipt){',
         'static int record(const Map& e,int op,int at,int wallet,Map& receipt,int us){'),
        ('wallet,pick};\n    int amount=0;', 'wallet,pick,us};\n    int amount=0;'),
        ('    Set(e,"strata",save(b));\n    Add(e,"ledger",receipt);',
         '''    if((op==Prepare||op==Compare)&&us)Set(receipt,"at_us",us);
    Set(e,"strata",save(b));
    Add(e,"ledger",receipt);'''),
        ('return record(e,I(entry,"op"),I(entry,"at"),wallet,rebuilt)==Ok',
         '''if(Has(entry,"at_us")&&!Integer(Get(entry,"at_us")))return false;
    return record(e,I(entry,"op"),I(entry,"at"),wallet,rebuilt,I(entry,"at_us"))==Ok'''),
        ('Fieldwork::record(e,op,Bore::clock(D),I(D,"credits"),row);',
         'Fieldwork::record(e,op,Bore::clock(D),I(D,"credits"),row,ZGStrata::micro372(N(D,"district_elapsed")));'))
    mark='int ReaderRevision=-1;'
    change('Workbench298.inl',
        (mark,mark+'\n'+unit('slide_ui372.inl').strip()),
        ('if(!evt.IsRepeat()){ReaderIssue.Empty();ReaderRevision=-1;Runtime->Execute(TEXT("close"));Rebuild();}',
         'if(!evt.IsRepeat())LeaveScope372(key==EKeys::Escape);'),
        ('b.Revision!=ReaderRevision||b.Result||ZGStrata::count(b)!=2||b.Ready>at||',
         'b.Revision!=ReaderRevision||b.Result||ZGStrata::count(b)!=2||Left372(b,d)||'),
        ('    slot(TEXT("2   对照"),samples.Two);', '    slot(TEXT("2   对照"),samples.Two);\n    if(n==2)Kicker(body,SlideId372(samples));'),
        ('else if(!WFEconomy::Equipped(econ,ZGBus::Lab))Kicker(body,TEXT("缺分析仪"),WFBenchColor::Amber);',
         '''else if(!WFEconomy::Equipped(econ,ZGBus::Lab))Kicker(body,TEXT("启明港 · 船装加装分析仪"),WFBenchColor::Amber);
    else if(box&&samples.Ready){Progress372(body,samples);Kicker(body,TEXT("右侧读片仪取报告"));}'''),
        ('''        body->AddSlot().AutoHeight()[Dynamic([this,until=samples.Ready](){
            auto remaining=until-WFEconomy::ProspectTime(Runtime->Game->Session.Data());
            return remaining>0?FString::Printf(TEXT("读片中    %d s"),remaining):FString(TEXT("1    取报告"));
        },24)];
    }else Topic(body,FString::Printf(TEXT("1    读片    %d s"),ZGStrata::TestSeconds),23);''',
         '''        Progress372(body,samples,true);
        Kicker(body,TEXT("可离开 · 科研档案可取"));
    }else{
        Kicker(body,TEXT("制片后两份样品均不可捐出"),WFBenchColor::Amber);
        Topic(body,FString::Printf(TEXT("1    读片    %d s"),ZGStrata::TestSeconds),23);
    }'''),
        ('auto op=[this,right,available,serial,number,turn,ready=b.Ready]',
         'auto op=[this,right,available,serial,number,turn,first=b.One.Batch,second=b.Two.Batch,ready=b.Ready,sub=b.SlideUS]'),
        ('auto button=BenchButton(name,label,[this,code,serial,number,turn](){',
         'auto button=BenchButton(name,label,[this,code,serial,number,turn,first,second,ready,sub](){'),
        ('const auto answer=g.Session.FieldAction(code,serial,number,turn);',
         '''const auto data372=g.Session.Data();
                const auto live372=WFEconomy::Logbook(M(data372,"economy"));
                const bool lab372=code==ZGStrata::Compare||code==ZGStrata::Prepare;
                if(lab372&&!ZGStrata::same372(live372,first,second,serial,ready,sub)){
                    FieldReply=TEXT("岩样已换，请核对批次");Rebuild();return;
                }
                const auto answer=g.Session.FieldAction(code,serial,number,lab372?ZGAssay::turn(WFEconomy::ProspectTime(data372)):turn);'''),
        ('''button->SetEnabled(TAttribute<bool>::CreateLambda([this,ready](){
                return WFEconomy::ProspectTime(Runtime->Game->Session.Data())>=ready;''',
         '''button->SetEnabled(TAttribute<bool>::CreateLambda([this,first,second,serial,ready,sub](){
                const auto d372=Runtime->Game->Session.Data();
                const auto live372=WFEconomy::Logbook(M(d372,"economy"));
                return ZGStrata::same372(live372,first,second,serial,ready,sub)&&!Left372(live372,d372);'''),
        ('Kicker(mid,TEXT("砾环报告"));','Kicker(mid,FString(TEXT("砾环报告    "))+SlideId372(b));'),
        ('if(b.Ready){Kicker(right,TEXT("读片台占用"));goal(1,TEXT("分析台"));return;}',
         'if(b.Ready){Kicker(right,SlideId372(b));Progress372(right,b);goal(1,TEXT("查看薄片"));return;}'),
        ('sheet(b.One,TEXT("主样"));sheet(b.Two,TEXT("对照样"));',
         'sheet(b.One,TEXT("主样"));sheet(b.Two,TEXT("对照样"));\n        if(n==2)Kicker(mid,SlideId372(b));'),
        ('''                right->AddSlot().AutoHeight()[Dynamic([this,b](){
                    int secs=b.Ready-WFEconomy::ProspectTime(Runtime->Game->Session.Data());
                    return secs>0?FString::Printf(TEXT("读片中    %d s"),secs):FString(TEXT("读片完成"));
                },24)];
                op(FS::Compare,TEXT("取报告"),true,false);
            }else if(lab)op(FS::Prepare,FString::Printf(TEXT("读片    %d s"),FS::TestSeconds),true,true);''',
         '''                Progress372(right,b);
                Kicker(right,TEXT("可离开 · 双样已封"));
                op(FS::Compare,TEXT("取报告"),lab,true);
            }else if(lab){
                Kicker(right,TEXT("制片后两份样品均不可捐出"),WFBenchColor::Amber);
                op(FS::Prepare,FString::Printf(TEXT("读片    %d s"),FS::TestSeconds),true,true);
            }'''))
