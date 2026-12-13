"""An orbital terminal, visible from the hangar, the escape corridor and the turn."""
def install(read,write,unit,patch,version):
    f="WayfarerHangarSigns.cpp"
    k="UPrimitiveComponent* dawn(AWayfarerWorld& Owner,"
    s=patch(read(f),k,unit("dawn_moorings.inl")+"\n"+k)
    k="if(Exterior){DawnPort H(M);H.build();}"
    s=patch(s,k,k+"\n    else if(Row==1){DawnMoorings D(M);D.build();}")
    write(f,s)
    f="WayfarerNearStations.cpp"
    write(f,patch(read(f),'for(int layer=0;layer<1;layer++){','for(int layer=0;layer<2;layer++){'))
