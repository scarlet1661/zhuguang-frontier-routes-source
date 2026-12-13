"""Carry one pair of optical alignment marks through the three loader berths."""
def install(read,write,unit,patch,version):
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    def change(a,b):
        nonlocal s
        s=patch(s,a,b)
    start='static void leadIn(AWayfarerWorld& Owner,USceneComponent* Room,Metal& M,int Side,const FString& PortID)'
    change(start,unit('range_line.inl')+'\n'+start.replace('M,int','M,Metal& Line,int'))
    change('M.pad(Side>0?Lamp:Frost,0,upper-65,70,91,116.,123.,13,4.);','''if(d>0.){
                Line.place(P(x,0),Y,Z,X);
                Line.pad(Frost,0,upper-65,103,91,116.,123.,13,4.);
            }else M.pad(Side>0?Lamp:Frost,0,upper-65,70,91,116.,123.,13,4.);''')
    change('Metal Fixed;\n        highBayMetal(Fixed);','Metal Fixed,Line;\n        highBayMetal(Fixed);')
    change('leadIn(Owner,Room,Fixed,Side,Port.Id);','''rangeGlass(Fixed,Line,Side);
            leadIn(Owner,Room,Fixed,Line,Side,Port.Id);''')
    hook='Fixed.mount(Owner,Room,Room,Finish,TEXT("FreightThreshold"));'
    change(hook,hook+'''
        UMaterialInterface* Datum[Count]={};
        Datum[Frost]=facing(Owner,{.09f,.62f,.56f},{.079f,4.2f,3.31f},.24f,.17f);
        if(!Datum[Frost])return false;
        Line.mount(Owner,Room,Room,Datum,TEXT("OpticalDatum"));''')
    write(name,s)
