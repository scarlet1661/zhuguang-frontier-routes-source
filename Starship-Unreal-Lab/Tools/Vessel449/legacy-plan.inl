TArray<FWayfarerBay> FWayfarerCargo::LegacyPlan449(const Map& D)
{
    TArray<Map> Bins[5];for(int32 B=0;B<5;B++)for(int32 J=0;J<BayCapacity[B];J++)Bins[B].Add(Make());TArray<FIntPoint> Addresses;for(int32 B:{0,1,3,2,4})for(int32 J=0;J<BayCapacity[B];J++)Addresses.Add(FIntPoint(B,J));
    int32 Contract=In(S(D,"stage"),{"available","delivered","settled"})?0:I(D,"loaded")*4;for(int32 J=0;J<Contract;J++){auto At=Addresses[J];auto Order=S(D,"order_key");auto Label=WFCargoLabels::ContractBatch(D,J/4);Bins[At.X][At.Y]=Make({{"kind",(Order==TEXT("bulk")||Order==TEXT("industrial_bulk"))||(Order==TEXT("greenhouse")&&J<4)?"equipment":(WFCatalog::StateContract(D)&&WFCatalog::StateContract(D)->Cold)?"medical":"supplies"},{"role","contract"},{"label_name",Label.Name},{"label_good",Label.Good}});}
    TArray<FIntPoint> Trade;for(int32 J=WFEconomy::Capacity(M(D,"economy"))-1;J>=FMath::Max(Contract,WFEconomy::Reserved(D));J--)Trade.Add(Addresses[J]);auto Cells=TradeCells(M(D,"economy"),Trade.Num());
    for(int32 J=0;J<Cells.Num();J++)if(!Cells[J].IsEmpty()){auto At=Trade[J];Bins[At.X][At.Y]=Make({{"kind",Cells[J]==TEXT("medicine")?"medical":"trade"},{"role","trade"},{"good",Cells[J]}});}
    TArray<FWayfarerBay> Result;for(int32 J=0;J<5;J++)Result.Add(Profile(Bins[J],J));return Result;
}
