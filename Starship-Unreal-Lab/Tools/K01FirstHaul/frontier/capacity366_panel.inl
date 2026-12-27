if(CharterPage==4&&b.Serial){
            namespace Cap366=ZGCapacity366;
            if(!WFEconomy::Statement363(d,StatementBook363)||!StatementBook363.balanced366(b)){
                Kicker(Mid,TEXT("产线账未核平"),WFBenchColor::Amber);return;
            }
            const auto& history366=StatementBook363;
            const int home366=Ch::origin(b.Plan.Lane);
            const int station366=Plant366<0?home366:Plant366;
            const int born366=history366.First366[station366];
            const bool own366=born366>=0;
            const int lot366=Cap366::lot(station366);
            const TCHAR* titles366[]={TEXT("启明 · 备件"),TEXT("青禾 · 食品"),TEXT("石脊 · 矿料")};
            const TCHAR* raw366=station366==0?TEXT("矿料"):TEXT("备件");
            auto pick366=SNew(SHorizontalBox);
            for(int i366=0;i366<3;++i366){
                pick366->AddSlot().FillWidth(1).Padding(1,0,1,8)[BenchButton(
                    FString::Printf(TEXT("co:line:%d"),i366),titles366[i366],
                    [this,i366](){Plant366=i366;Page366=0;Rebuild();},true,station366==i366,false,false,EBenchControl::Tab)];
            }
            Mid->AddSlot().AutoHeight()[pick366];
            auto status366=[&](const Cap366::Run& run366){
                if(run366.Potential)return FString::Printf(TEXT("+%d U"),run366.Potential);
                TArray<FString> causes366;
                if(run366.lack())causes366.Add(FString::Printf(TEXT("缺%s %d U"),raw366,run366.lack()));
                if(station366==2&&!run366.Meals)causes366.Add(TEXT("缺食品 1 U"));
                if(run366.Shortage>=2)causes366.Add(TEXT("口粮短缺"));
                if(run366.Space<lot366)causes366.Add(FString::Printf(TEXT("仓位差 %d U"),lot366-run366.Space));
                return FString::Join(causes366,TEXT(" · "));
            };
            const auto now366=Cap366::beforeStep(x362,b).Line[station366];
            const auto future366=Cap366::forecast(x362,b,station366,!own366);
            auto material366=FString::Printf(TEXT("%s %d / %d"),raw366,now366.Primary,now366.Required);
            if(station366==2)material366+=FString::Printf(TEXT("   食品 %d / 1"),now366.Meals);
            Row298(Mid,TEXT("现存 / 每次用量  U"),material366);
            Row298(Mid,TEXT("可用仓位 / 需要  U"),FString::Printf(TEXT("%d / %d"),now366.Space,lot366));
            if(future366.At)Row298(Mid,FString::Printf(TEXT("第 %d 班 · %s"),future366.At,own366?TEXT("预计"):TEXT("扩建后预计")),
                status366(future366),future366.Made?WFBenchColor::Good:WFBenchColor::Amber);
            Ruling(Mid,9);
            const auto& entries366=history366.Windows366;
            int first366=0;
            if(own366)while(first366<entries366.Num()&&entries366[first366].Line[station366].At<=born366)++first366;
            const int count366=entries366.Num()-first366;
            int used366=0,total366=0;
            for(int i366=first366;i366<entries366.Num();++i366){
                auto& item366=entries366[i366].Line[station366];
                if(own366?item366.Made:item366.Potential)++used366;
                total366+=item366.Made;
            }
            const int pages366=FMath::Max(1,(count366+3)/4);
            Page366=FMath::Clamp(Page366,0,pages366-1);
            auto strip366=SNew(SHorizontalBox);
            strip366->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(
                FString::Printf(TEXT("%s    %d / %d 次"),own366?TEXT("实际开工"):TEXT("历史可开工"),used366,count366),21,WFBenchColor::Text)];
            if(pages366>1){
                strip366->AddSlot().AutoWidth().Padding(4,0,8,0).VAlign(VAlign_Center)[WatchLabel(
                    FString::Printf(TEXT("%d / %d"),Page366+1,pages366),17,WFBenchColor::Secondary)];
                for(int side366:{-1,1})strip366->AddSlot().AutoWidth().Padding(2,1)[SNew(SBox).WidthOverride(54)[BenchButton(
                    side366<0?TEXT("co:recent366"):TEXT("co:earlier366"),side366<0?TEXT("‹"):TEXT("›"),
                    [this,side366](){Page366+=side366;Rebuild();},Page366+side366>=0&&Page366+side366<pages366)]];
            }
            Mid->AddSlot().AutoHeight().Padding(0,1,0,5)[strip366];
            if(!count366)Kicker(Mid,TEXT("尚未到排产班"));
            for(int j366=0;j366<4;++j366){
                const int pos366=entries366.Num()-1-Page366*4-j366;
                if(pos366<first366)break;
                const auto& sample366=entries366[pos366].Line[station366];
                const bool ran366=sample366.Potential>0;
                const auto tint366=ran366?(own366?WFBenchColor::Good:WFBenchColor::Secondary):WFBenchColor::Amber;
                const FString line366=!own366&&ran366?FString(TEXT("条件具备")):status366(sample366);
                auto row366=SNew(SHorizontalBox);
                row366->AddSlot().AutoWidth().Padding(0,4,13,4)[GaugeRail(4,18,tint366)];
                row366->AddSlot().FillWidth(1).VAlign(VAlign_Center)[DataRow(
                    FString::Printf(TEXT("第 %d 班"),sample366.At),line366,tint366,false)];
                Mid->AddSlot().AutoHeight().Padding(0,2)[row366];
            }
            if(!own366)Kicker(Mid,TEXT("按当班余料和空位回看，未计入产量"));
            Right->AddSlot().AutoHeight().Padding(0,0,0,8)[Stage246(TEXT("workcell"),112)];
            Row298(Right,titles366[station366],FString::Printf(TEXT("每 4 班至多 +%d U"),lot366));
            if(own366){
                LeadAmount(Right,FString::Printf(TEXT("第 %d 班扩建后 · 本站增产"),born366),GroupCR(total366),TEXT("U"),WFBenchColor::Good,40);
                Row298(Right,TEXT("扩建支出"),TEXT("640 CR"));
                int sale366=0,receipts366=0,paid366=0;
                for(const auto& v366:history366.Ships)for(const auto& r366:v366.Routes){
                    if(Ch::origin(r366.Lane)!=station366)continue;
                    for(const auto& p366:r366.Trips)if(p366.Start>born366){
                        ++receipts366;sale366+=p366.Sales;paid366+=p366.profit();
                    }
                }
                Ruling(Right,9);
                Kicker(Right,FString::Printf(TEXT("扩建后本站始发 · 已签收 %d 趟"),receipts366));
                Row298(Right,TEXT("货款"),GroupCR(sale366)+TEXT(" CR"));
                Row298(Right,TEXT("运单净利"),GroupCR(paid366,true)+TEXT(" CR"));
            }else{
                LeadAmount(Right,TEXT("一次投入"),TEXT("640"),TEXT("CR"),WFBenchColor::Text,40);
                if(!b.Active||station366!=home366)Kicker(Right,TEXT("仅能扩建当前经营线的始发站"));
                else{
                    Row298(Right,TEXT("周转金"),GroupCR(b.Float)+TEXT(" CR"));
                    if(b.Float<Ch::Injection)Kicker(Right,FString::Printf(TEXT("还差 %d CR"),Ch::Injection-b.Float),WFBenchColor::Amber);
                    act(Right,Ch::Expand,TEXT("确认扩建    640 CR"));
                }
            }
            Kicker(Right,TEXT("增产归当地库存 · 不派发现金"));
            return;
        }