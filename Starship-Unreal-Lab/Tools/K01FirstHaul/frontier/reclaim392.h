// On-demand view of the same district shifts that produced the saved receipt.
// Reconstruct the mill inlet before dispatch: outgoing cargo can free a full bin.
namespace ZGReclaim392 {
enum Cause { Parts=1, Meals=2, Warehouse=4 };
struct Paper {int Left=0,Right=0;};
inline int inlet(ZGRegion::State x){
    using namespace ZGRegion;
    Activity a;
    ++x.Shift;land(x,a);consume(x,a);
    return (x.Qty[MineParts]<2?Parts:0)|(x.Qty[MineFood]<1?Meals:0)|(space(x,MineOre)<6?Warehouse:0);
}
struct Run {
    int Paid=0,Opened=0,Through=0,Added=0,Skipped=0,Why=0;
    int On[4]={};
    bool sign(int at,int cost,int permits){
        if(at<Through||cost!=-ZGStrata::Cost||permits<=Paid||(Paid&&Added!=4))return false;
        Run next;
        next.Paid=Paid+1;next.Opened=next.Through=at;
        *this=next;
        return true;
    }
    bool observe(int at,int stop,int base,int spaceLeft,int increase,int remaining){
        if(!Paid||at!=Through+1||Added>=4)return false;
        const bool eligible=base>=6&&spaceLeft>=1;
        if(increase!=int(eligible)||remaining!=4-Added-increase)return false;
        if(increase)On[Added++]=at;
        else{
            // With an operating extraction line it was the final berth for
            // the extra unit that was unavailable, not a shortage of inputs.
            if(base>=6)stop=Warehouse;
            if(!stop)return false;
            Skipped=at;Why=stop;
        }
        Through=at;
        return true;
    }
    bool matches(const ZGStrata::Notes& notes,int permits)const{
        return permits==Paid+notes.Grant&&notes.Support==(Paid?4-Added:0)&&
            notes.Made==(Paid?4*(Paid-1)+Added:0);
    }
};
}
