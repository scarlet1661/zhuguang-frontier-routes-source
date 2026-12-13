"""Installed five-berth kit. It is parented to the original berth switch.
Only visual parts are replaced. The assay cells and the moving latches remain
on their original pivots, including the optional investment decks."""
def install(read,write,unit,patch,version):
    n='WayfarerCabinPresentation.cpp'
    s=patch(read(n),'Dress(Coat,FVector(403.52,181.5,178.702),0.,true);',
        'Dress(Coat,FVector(403.52,192.5,178.702),0.,true);')
    key='Dress(Hold,FVector::ZeroVector,0.,false);'
    s=patch(s,key,key+'\n'+unit('bearers.inl'))
    write(n,s)
    n='WayfarerCargoPresentation.cpp'
    s=patch(read(n),'TintLot(FLinearColor(.665f,.743f,.628f),FLinearColor(.348f,.55f,.425f)); // spares',
        'TintLot(FLinearColor(.818f,.875f,.72f),FLinearColor(.225f,.38f,.28f)); // spares')
    write(n,s)
