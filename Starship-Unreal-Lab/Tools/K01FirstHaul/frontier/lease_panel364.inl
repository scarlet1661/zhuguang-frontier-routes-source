        namespace Lease364=ZGLease364;
        const auto* town364=Ch::origin(b.Plan.Lane)==Ch::Hub?TEXT("启明"):
            Ch::origin(b.Plan.Lane)==Ch::Farm?TEXT("青禾"):TEXT("石脊");
        const bool open364=b.End>at;
        const bool expired364=b.End>0&&!open364;
        Mid->AddSlot().AutoHeight().Padding(0,0,0,8)[Stage246(b.Stored?TEXT("rack"):TEXT("hold"),b.Stored?112:150)];
        Row298(Mid,FString::Printf(TEXT("%s寄存  %d / 8 U"),town364,b.Stored),
            b.Stored?FString::Printf(TEXT("货本 %d CR"),b.Basis):
                FString(open364?TEXT("空仓"):expired364?TEXT("已到期"):TEXT("未租")));
        if(open364){
            Row298(Mid,FString::Printf(TEXT("第 %d 班到期"),b.End),FString::Printf(TEXT("余 %d 班"),b.End-at));
        }else{
            if(b.Stored)Row298(Mid,FString::Printf(TEXT("第 %d 班已到期"),b.End),TEXT("只出不进"),WFBenchColor::Amber);
            const auto rent364=WFEconomy::CharterQuote(d,Ch::Rent,b.Plan,0,CharterShip);
            if(I(rent364,"reason")==Ch::Cash)
                Row298(Mid,expired364?TEXT("续租 18 CR"):TEXT("租仓 18 CR"),
                    FString::Printf(TEXT("周转金差 %d CR"),Ch::LeaseFee-b.Float),WFBenchColor::Amber);
            else choice(Mid,TEXT("co:op:8"),FString::Printf(TEXT("%s 8 班    %d CR"),
                    expired364?TEXT("续租"):TEXT("租仓"),Ch::LeaseFee),rent364);
        }
        if(!b.Stored){
            if(!open364){
                Row298(Mid,TEXT("当前本地收货余位"),FString::Printf(TEXT("%d U"),Lease364::opening(x362,b)));
                Kicker(Mid,TEXT("到期不扣费 · 余货可发运或在当地卖出"));
            }
        }else{
            const int count364=Lease364::portion(x362,b);
            if(Lease364::opening(x362,b)==0){
                const auto turn364=Lease364::estimate(x362,b);
                const auto when364=turn364.Steps?
                    FString::Printf(TEXT("留仓估计 %d 班后可卖 %d U"),turn364.Steps,turn364.Units):
                    FString(TEXT("等当地腾出 1 U"));
                Row298(Mid,FString::Printf(TEXT("%s满仓"),town364),when364,WFBenchColor::Amber);
            }else{
                const auto local364=WFEconomy::CharterQuote(d,Ch::ClearLot,b.Plan,count364,CharterShip);
                const int credit364=I(local364,"float")-b.Float;
                const auto label364=Has(local364,"reason")?FString(TEXT("当地卖出")):
                    count364?FString::Printf(TEXT("卖 %d U   +%d CR    留 %d U"),count364,credit364,b.Stored-count364):
                    FString::Printf(TEXT("清仓    +%d CR"),credit364);
                choice(Mid,TEXT("co:return"),label364,local364);
            }
            if(b.Run>=b.Plan.Runs&&!b.Mode)Kicker(Mid,TEXT("原线需续签 · 清空再改线或收船"));
            else if(b.Stop)Kicker(Mid,TEXT("复航优先用存货 · 清空再改线或收船"));
            else Kicker(Mid,TEXT("原线优先用存货 · 改线或收船前须出清"));
        }
        if(open364&&b.Stored<8){
            auto lot=WFEconomy::CharterQuote(d,Ch::BuyLot,b.Plan,1,CharterShip);
            choice(Mid,TEXT("co:lot"),Has(lot,"reason")?FString(TEXT("备货 1 U")):
                FString::Printf(TEXT("备货 1 U      %d CR"),b.Float-I(lot,"float")),lot);
        }
