// Walk only verified receipts of this employment. A zero on Attend is
// the successful last tick. Recall is not a completion and a pilot finishing
// their own check is not a takeover unless it interrupts the same open job.
int WatchPage389=0,Worker389=-1;
void Record389(TSharedRef<SVerticalBox> Box389,const Map& D389,int Legs389){
    const auto Econ389=M(D389,"economy"),W389=M(Econ389,"watch");
    const int Hire389=I(M(D389,"engineer"),"employment");
    if(Worker389!=Hire389){Worker389=Hire389;WatchPage389=0;}
    const auto& Entries389=A(Econ389,"ledger");
    struct FDone389 {int Task,Seconds,Shift;};
    TArray<FDone389> Finished389;
    int Active389=0,Worked389=0;
    FString Where389,Takeover389;
    int Start389=Entries389.Num();
    for(int I389=Entries389.Num()-1;I389>=0;--I389){
        const auto Line389=Entries389[I389]->AsObject();
        if(S(Line389,"kind")==TEXT("crew_hire")&&I(Line389,"employment")==Hire389){
            Start389=I389+1;break;
        }
    }
    for(int Pos389=Start389;Pos389<Entries389.Num();++Pos389){
        const auto Row389=Entries389[Pos389]->AsObject();
        if(S(Row389,"kind")!=TEXT("watch_action")||I(Row389,"worker")!=Hire389)continue;
        const int Op389=I(Row389,"op"),Job389=I(Row389,"task");
        if(Op389==3||Op389==4){
            Active389=Job389;Worked389=0;Where389=S(Row389,"hull");continue;
        }
        if(!Active389||S(Row389,"hull")!=Where389)continue;
        if(Op389==5){Active389=0;continue;}
        if(Job389!=Active389)continue;
        if(Op389==6){
            ++Worked389;
            if(I(Row389,"ticks")>0)continue;
            Finished389.Add(FDone389{Job389,Worked389,I(Row389,"shift")});
            Active389=0;
        }else if(Op389==1||Op389==2){
            Takeover389=FString::Printf(TEXT("第 %d 班 · 你接手%s"),I(Row389,"shift"),
                Job389==1?TEXT("收报"):TEXT("核舱"));
            Takeover389+=Worked389?FString::Printf(TEXT("  ·  已做 %d 秒"),Worked389):TEXT("  ·  未计时");
            Active389=0;
        }
    }
    Row298(Box389,FString::Printf(TEXT("同行 %d 程"),Legs389),
        Legs389>=3?TEXT("配合熟练 · 各省 1 秒"):FString::Printf(TEXT("再同行 %d 程可提速"),3-Legs389));
    if(Bench==EBench::Work)Row298(Box389,TEXT("薪酬"),FString::Printf(TEXT("%d CR / 趟"),WFEngineer::Wage));
    if(WFEconomy::WatchCurrent(Econ389,1)||WFEconomy::WatchCurrent(Econ389,2)){
        const auto Log389=WFEconomy::WatchBook(Econ389);
        auto Who389=[&](int Job389,const char* Field389)->FString{
            if(!WFEconomy::WatchCurrent(Econ389,Job389))return TEXT("—");
            return S(Log389,Field389)==TEXT("pilot")?TEXT("本人"):TEXT("轮机员");
        };
        Row298(Box389,TEXT("本班收报 / 核舱"),Who389(1,"called")+TEXT(" / ")+Who389(2,"countedBy"));
    }
    if(Finished389.IsEmpty()){
        Kicker(Box389,TEXT("暂无完成记录"));
    }else{
        Row298(Box389,FString::Printf(TEXT("收报 %d 次"),I(W389,"comms")),
            FString::Printf(TEXT("核舱 %d 次"),I(W389,"stow")));
        const int LastPage389=(Finished389.Num()-1)/3;
        WatchPage389=FMath::Clamp(WatchPage389,0,LastPage389);
        for(int N389=0;N389<3;++N389){
            const int Idx389=Finished389.Num()-1-WatchPage389*3-N389;
            if(Idx389<0)break;
            const auto& Done389=Finished389[Idx389];
            Row298(Box389,FString::Printf(TEXT("第 %d 班  ·  %s"),Done389.Shift,Done389.Task==1?TEXT("收报"):TEXT("核舱")),
                FString::Printf(TEXT("到岗 %d 秒"),Done389.Seconds),WFBenchColor::Good);
        }
        if(LastPage389>0){
            auto Pager389=SNew(SHorizontalBox);
            for(int Step389:{-1,1}){
                const int Next389=WatchPage389+Step389;
                Pager389->AddSlot().FillWidth(1.f).Padding(2)
                    [BenchButton(Step389<0?TEXT("watch:newer"):TEXT("watch:older"),Step389<0?TEXT("较新记录"):TEXT("更早记录"),
                     [this,Next389,Hire389](){
                         if(Hire389==I(M(Runtime->Game->Session.Data(),"engineer"),"employment"))WatchPage389=Next389;
                         Rebuild();
                     },Next389>=0&&Next389<=LastPage389)];
            }
            Box389->AddSlot().AutoHeight()[Pager389];
        }
    }
    if(!Takeover389.IsEmpty())Kicker(Box389,Takeover389,WFBenchColor::Amber);
}
