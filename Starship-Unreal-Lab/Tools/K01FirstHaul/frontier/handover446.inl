// Local shift handovers. Only reconstructed on the verified ledger path.
// Never persist a second reputation, alter stock, sign a job or award cash.
namespace ZGKeeper446 {
enum Cargo { Unset, Pump, Parts, Food, Harvest, Ore };
struct Slip {
    Cargo Item=Unset;
    int Through=0,Turn=0,Line=0;
    bool Complete=false,Company=false;
};
struct Station {
    Slip Recent,Repair;
    int PartsDue=0,FoodDue=0,Deadline=0,Missed=0;
    bool Handed=false;
    Cargo Missing=Unset;
    int due()const{return PartsDue+FoodDue;}
    bool shared()const{return Handed&&!due();}
    void shortage(Cargo what,int left,int deadline){
        if(left<=0)return;
        (what==Parts?PartsDue:FoodDue)+=left;
        Deadline=deadline;Missing=what;Missed=left;
        Repair={};
    }
    void accept(Cargo what,int delta,int through,int turn,int line,bool complete,bool company,bool free){
        if(delta<=0||through<delta)return;
        Recent={what,through,turn,line,complete,company};
        if(complete)Handed=true;
        // Each physical tranche offsets at most its own volume. A reserved
        // voyage already honours its own contract, even if it lands late.
        if(!free||!due()||(what!=Parts&&what!=Food))return;
        auto& gap=what==Parts?PartsDue:FoodDue;
        if(!gap)return;
        gap=gap>delta?gap-delta:0;
        if(!due()){Repair=Recent;Handed=true;}
    }
};
struct Log {
    Station Nursery,Pit;
    int Room=0,CanCut=0,Pending=0,Filter=0;
    void miss(const ZGCharter::Book& old,int now){
        if(!old.Active||old.Pledged<=0||now<=old.Expiry)return;
        const int to=ZGRegion::Roads[old.Plan.Lane].To;
        if(to==ZGRegion::MineParts||to==ZGRegion::MineFood)
            Pit.shortage(to==ZGRegion::MineParts?Parts:Food,old.Pledged,old.Expiry);
    }
    void company(int slot,int n,int turn,int line,bool bound){
        if(slot==ZGRegion::MineParts||slot==ZGRegion::MineFood)
            Pit.accept(slot==ZGRegion::MineParts?Parts:Food,n,n,turn,line,true,true,!bound);
    }
    void personal(const FString& port,const FString& order,const FString& good,bool sale,
                  int previous,int through,int turn,int line,bool complete){
        if(port==TEXT("meadow")){
            if((sale&&good==TEXT("parts"))||(!sale&&order==TEXT("greenhouse")))
                Nursery.accept(sale?Parts:Pump,through-previous,through,turn,line,complete,false,true);
        }else if(port==TEXT("mine_surface")){
            const bool parts=sale?good==TEXT("parts"):order==TEXT("mine_supply");
            const bool food=sale?good==TEXT("food"):order==TEXT("mine_food");
            if(parts||food)Pit.accept(parts?Parts:Food,through-previous,through,turn,line,complete,false,true);
        }else if(!sale&&port==TEXT("haven")){
            if(order==TEXT("meadow_return"))Nursery.accept(Harvest,through-previous,through,turn,line,complete,false,false);
            if(order==TEXT("mine_ore"))Pit.accept(Ore,through-previous,through,turn,line,complete,false,false);
        }
    }
};
}
