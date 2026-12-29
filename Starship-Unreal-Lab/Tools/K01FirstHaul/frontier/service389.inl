// Only a matched reservation and settlement under this hire count. In
// particular, a captain can have flown together before opening the first watch.
static int PaidBefore389(const List& Rows389,int Before389,int Hire389){
    if(Hire389<=0)return 0;
    int Count389=0,Leg389=-1;
    FString End389;
    for(int Pos389=Before389-1;Pos389>=0;--Pos389){
        const auto Entry389=Rows389[Pos389]->AsObject();
        if(I(Entry389,"employment")!=Hire389)continue;
        const auto Kind389=S(Entry389,"kind");
        if(Kind389==TEXT("crew_hire"))break;
        if(Kind389==TEXT("crew_paid")){
            End389=S(Entry389,"port");Leg389=I(Entry389,"leg");
        }else if(Kind389==TEXT("crew_reserve")&&Leg389==I(Entry389,"leg")){
            const auto Start389=S(Entry389,"origin");
            if(!Start389.IsEmpty()&&!End389.IsEmpty()&&Start389!=End389)++Count389;
            Leg389=-1;
            if(Count389==9999)break;
        }
    }
    return Count389;
}
int PaidLegs389(const Map& E,int Hire389){
    const auto& Rows389=A(E,"ledger");
    return PaidBefore389(Rows389,Rows389.Num(),Hire389);
}
int DutySeconds389(const Map& E,int Role389,int Paid389){
    const int Skill389=I(M(E,"watch"),Role389==1?"comms":"stow");
    return 5-FMath::Min(2,Skill389)-int(Paid389>=3);
}
