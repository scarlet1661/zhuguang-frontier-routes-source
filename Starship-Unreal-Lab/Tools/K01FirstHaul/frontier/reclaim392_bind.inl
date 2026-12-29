if(trail363){
    const int op392=I(Entry,"op");
    if(op392==ZGStrata::Deposit&&I(Entry,"report")){
        trail363->Papers392.Add(ZGReclaim392::Paper{I(M(Entry,"primary"),"id"),I(M(Entry,"secondary"),"id")});
    }else if(op392==ZGStrata::BackWorks){
        const int step392=I(M(Replay,"district"),"shift");
        if(!trail363->Recovery392.sign(step392,I(Entry,"delta"),trail363->Papers392.Num()))return false;
    }
}