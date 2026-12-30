// T0049. Replay each sale from a fresh lot, via the actual public assay block.
// No UI, player data, mine reroll or invented price multipliers.
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include "assay.h"
using namespace ZGAssay;

struct Result {
    int Value=-100000, Paid=0, Gross=0, Waste=0, Elapsed=0, Steps=0;
};
static Result earnings(int site,int lane,int when,int room,int destination){
    Lot tray;
    Posting ping;
    constexpr int credits=5050;
    assert(operate(tray,ping,BoreFirst+lane-1,site,Belt,when,room,credits));
    assert(operate(tray,ping,Read,site,Belt,tray.Ready,room,credits));
    const Body initial=face(site,tray.Lease,lane);
    Result best;
    for(int cutMode:{Hire,LeaseSelective}){
        Posting took,loaded;
        auto ore=tray;
        if(!operate(ore,took,cutMode,site,Belt,tray.Ready,room,credits))continue;
        assert(took.Delta==-initial.Fee);
        assert(operate(ore,loaded,Load,site,Belt,ore.Ready,room,credits+took.Delta));
        assert(loaded.Cargo==ore.Units && ore.Units<=room);
        assert(ore.Metal+ore.Discarded==initial.Grade*initial.Units);
        int loadedAt=ore.Clock+18*((ore.Units+7)/8);
        for(int port=Belt;port<=Foundry;++port){
            if(destination&&port!=destination)continue;
            const int travel=port==Belt?0:port==North?76:92;
            for(int how:{0,int(Wash),int(Mill)}){
                Lot cargo=ore;
                int arrival=loadedAt, cost=-took.Delta;
                if(how){
                    Posting fee,packed;
                    assert(operate(cargo,fee,how,site,Belt,arrival,room,credits-cost));
                    cost-=fee.Delta;
                    arrival=cargo.Ready;
                    assert(operate(cargo,packed,Pack,site,Belt,arrival,room,credits-cost));
                }
                assert(cargo.Metal+cargo.Discarded==initial.Grade*initial.Units);
                assert(cargo.Cost==cost);
                arrival+=travel;
                Posting sale;
                assert(operate(cargo,sale,Sell,site,port,arrival,room,credits-cost));
                assert(sale.Delta==sale.Sold && -sale.Cargo==loaded.Cargo);
                const int earned=sale.Sold;
                Posting duplicate;
                assert(!operate(cargo,duplicate,Sell,site,port,arrival,room,credits-cost));
                assert(cargo.Clock==arrival);
                if(earned-cost>best.Value)best={earned-cost,cost,earned,cargo.Discarded,arrival-when,
                    100*port+10*(cutMode==LeaseSelective)+(how==Wash?1:how==Mill?2:0)};
            }
        }
    }
    assert(best.Value>-100000);
    return best;
}
int main(int argc,char** argv){
    assert(argc==3);
    const int first=std::atoi(argv[1]),end=first+std::atoi(argv[2]);
    assert(first>=0&&end<=2600000);
    for(int access=first;access<end;++access)for(int site=0;site<4;++site){
        const int start=access*4*Period;
        int buyer=0,units=0,grade=0,bonus=0,refined=0;
#ifndef PRIOR
        const Want w=want(site,access);
        buyer=w.Port;units=w.Units;grade=w.Grade;bonus=w.Pay;refined=w.Refined;
        assert(w.Until==start+480&&bonus>0&&units>0&&grade>0);
#endif
        for(int trial=0;trial<20;++trial){
            const int offset=trial<16?30*trial:0,only=trial>=17?trial-16:0,room=trial==16?4:24;
            std::printf("%d %d %d %d %d %d %d %d",access,site,trial,buyer,units,grade,bonus,refined);
            for(int line=1;line<=7;++line){
                auto f=face(site,access,line);
                Result r=earnings(site,line,start+offset,room,only);
                std::printf(" %d %d %d %d %d %d %d %d %d %d %d",response(f),width(f),f.Units,f.Hard,
                    f.Grade,r.Value,r.Paid,r.Gross,r.Waste,r.Elapsed,r.Steps);
            }
            std::putchar('\n');
        }
    }
}
