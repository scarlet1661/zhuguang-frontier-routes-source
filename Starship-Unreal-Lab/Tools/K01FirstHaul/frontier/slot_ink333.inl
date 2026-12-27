if(Scene==EPrismInk::LoadZone){
    // The same unit scale works for stowage and for the two construction totals.
    // A request is never solid before the cargo is physically on board.
    const int n=FMath::Clamp(int(Reading),1,8);
    const int have=FMath::Clamp(int(Terminal.X),0,n);
    const int held=FMath::Clamp(int(Terminal.Y),0,n-have);
    const int change=FMath::Clamp(int(Terminal.Z),0,Live?have:n-have-held);
    const float pitch=w/float(n),cy=h*.5f;
    if(pitch<6.f||h<6.f)return z;
    for(int k=0;k<n;++k){
        const float l=pitch*k+2.6f,r=pitch*(k+1)-2.6f,m=.5f*(l+r);
        const float top=2.f,bot=h-2.f;
        if(k<have){
            // Solid crate. A dark cut is a proposed release, never an empty slot.
            const bool release=Live&&k>=have-change;
            line(l,cy,r,cy,release?fire:salt,1.f,h-3.f);
            if(release)line(m-3,bot,m+3,top,coal,1.f,3.f);
        }else if(k<have+held||(!Live&&k<have+held+change)){
            const bool hold=k<have+held;
            if(hold){
                path({{l,top},{r,top},{r,bot},{l,bot},{l,top}},ice,1.f,2.65f);
            }else{
                // Open cup is deliberately distinct from a sealed reservation.
                path({{l,cy-1.f},{l,bot},{r,bot},{r,cy-1.f}},fire,1.f,2.75f);
                line(m-3.5f,top,m+3.5f,top,fire,1.f,2.75f);
            }
        }else{
            line(l+1,bot,r-1,bot,lead,.58f,2.6f);
        }
    }
    return z+3;
}
