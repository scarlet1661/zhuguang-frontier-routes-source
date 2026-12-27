"""No implicit lease extension. Partial clearance uses the same real intake and basis."""
def install(change,read,unit):
    cover='#include "WayfarerEconomy.h"'
    new=cover+'\n'+unit('lease364.h')
    change('Economy.cpp',(cover,new),
        ('const int err=propose(b,x,op,p,amount,own,cash,delta);','const int err=ZGLease364::commit(b,x,op,p,amount,own,cash,delta);'),
        ('{{"kind","charter_order"},{"rules",1},{"op",op}', '{{"kind","charter_order"},{"rules",(op==ClearLot&&amount>0)?2:1},{"op",op}'))
    change('ClientHUD.cpp',(cover,new))
    wb=read('WayfarerWorkbench298.inl')
    i=wb.index('        Mid->AddSlot().AutoHeight().Padding(0,0,0,9)[Stage246(b.Stored?')
    j=wb.index('        // Only the latest pact within this mandate.',i)
    old=wb[wb.index('        const auto cleared=Lim::tryOrder'):wb.index('        Row298(box,label,cleared.Code')]
    trial='''        auto stock364=b;auto depot364=x;
        int delta364=0;
        const int amount364=ZGLease364::portion(x,b);
        Lim::Trial cleared;
        cleared.Code=ZGLease364::commit(stock364,depot364,Ch::ClearLot,b.Plan,amount364,b.Own!=0,wallet,delta364);
        cleared.After=Lim::inspect(depot364,stock364);
        cleared.Stopped=stock364.Stop;
        cleared.Returned=stock364.Float-b.Float;
        const auto label=cleared.Code?FString(TEXT("清始发仓")):amount364?
            FString::Printf(TEXT("卖 %d U +%d CR"),amount364,cleared.Returned):
            FString::Printf(TEXT("清仓 +%d CR"),cleared.Returned);
'''
    change('Workbench298.inl',(wb[i:j],'        '+unit('lease_panel364.inl')),(old,trial))
