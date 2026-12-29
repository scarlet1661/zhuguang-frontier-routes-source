// Observe before and after the existing mutation, never simulate a second recovery.
    if(box392){
        const int prior392=x.Qty[ZGRegion::MineOre];
        const int ordinary392=a.Made[ZGRegion::Mine];
        const int room392=ZGRegion::space(x,ZGRegion::MineOre);
        Fieldwork::shift(E,x,a);
        if(!trail363->Recovery392.observe(requested,cause392,ordinary392,room392,
            x.Qty[ZGRegion::MineOre]-prior392,I(M(E,"strata"),"support")))return false;
    }else Fieldwork::shift(E,x,a);