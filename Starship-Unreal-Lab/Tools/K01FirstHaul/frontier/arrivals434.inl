namespace ZGIntake434 {
struct Parcel {
    Source Who;
    FString Site, Item, Ticket;
    int Turn, Line;
    Mark Receipt;
};
struct Journal {
    bool Open=false;
    TArray<Parcel> List;
    TMap<FString,int32> FilledAt;
    TMap<FString,int32> Totals;
    void add(Source who,const FString& site,const FString& item,const FString& ticket,
             int turn,int line,int previous,int through,int before,int after,int need=0){
        if(!Open)return;
        auto& last=FilledAt.FindOrAdd(site+TEXT("/")+item,-1);
        auto entry=compare(previous,through,before,after,need,turn,last);
        if(!entry.Received)return;
        Totals.FindOrAdd(ticket)+=entry.Received;
        List.Add(Parcel{who,site,item,ticket,turn,line,entry});
    }
};
}
