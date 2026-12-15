"""A receipt belongs to its original consignment, even once the next is selected."""
def apply(read,write,unit,patch,version):
    f='WayfarerClientHUD.cpp'
    s=read(f)
    title='                Row298(Receipts,TEXT("最近结算"),S(Last,"id"));'
    s=patch(s,title,title+'''
                // Derive the route strictly from the paid terms, never the ship's
                // current port, latest offer or destination of a later journey.
                const auto PaidTerms=M(Last,"terms");
                if(!S(Last,"id").IsEmpty()&&S(PaidTerms,"instance")==S(Last,"id")){
                    const FString Consignment=S(PaidTerms,"name");
                    const FString LoadPort=S(PaidTerms,"origin"),UnloadPort=S(PaidTerms,"destination");
                    if(!Consignment.IsEmpty())Line(Receipts,Consignment,22);
                    if(!LoadPort.IsEmpty()&&!UnloadPort.IsEmpty()){
                        const auto AName=WFEconomy::PortName(LoadPort),BName=WFEconomy::PortName(UnloadPort);
                        if(!AName.IsEmpty()&&!BName.IsEmpty())Line(Receipts,AName+TEXT("  →  ")+BName,20);
                    }
                    if(!Consignment.IsEmpty())Ruling(Receipts,9.f);
                }''')
    write(f,s)
