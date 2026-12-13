"""Recess lateral navigation lenses. Hoist intermodal units in distinct paint."""
import re
def install(read,write,unit,patch,version):
    head='WayfarerNearStations.h'
    write(head,patch(read(head),'class UWidgetComponent;','class UWidgetComponent;\n#define WAYFARER_HAS_PIER_SWEEP 1'))
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    # Retain axial beacons for hand flight. Perpendicular lenses face the crew
    # across 27 m. Louver the inspection slit and recess it in ordinary metal.
    a=s.index('            M.pad(Edge,0,upper-68,145,174')
    b=s.index('            M.pad(Seal,0,Heel(i)+49.',a)
    s=s[:a]+"""            M.pad(Edge,0,upper-68.,141.,164.,95.,102.,18.,5.);
            M.pad(Primer,0,upper-68.,125.,148.,101.,105.,17.,3.);
            M.pad(Seal,0,upper-51.,90.,46.,104.,108.,11.,2.5);
            for(int k:{-1,1}) {
                M.pad(Side>0?Lamp:Frost,k*16.,upper-51.,21.,12.,106.,109.,3.,1.);
                M.pad(Edge,k*52.,upper-85.,7.,39.,104.,109.,1.8,.9);
            }
            M.pad(HardSteel,0,upper-39.,97.,10.,106.,123.,3.,2.);
            for(int j=0;j<4;j++) M.pad(Edge,0,upper-88.-j*10.,72.,5.,104.,111.,1.,.7);
""" + s[b:]
    # Dedicated car finish. Keep the ground station palette intact and never
    # change a wheel seat, tank, tie or the swept volume.
    a=s.index('static void lighterFreightNear(')
    b=s.index('static void portLighter(',a)
    choices=iter(['Porcelain','Mark','Glass','Glass','Mark','Porcelain','Glass','Mark','Glass']*2)
    q,n=re.subn(r'\{\w+(?=,0,\{[^\n]+// freight unit)',lambda m:'{'+next(choices),s[a:b])
    assert n==18,n
    s=s[:a]+q+s[b:]
    line='Tram=Car.mount(Owner,Track,Track,Paint,TEXT("PortLighter"));'
    s=patch(s,line,"""UMaterialInterface* Coach[Count];
    for(int i=0;i<Count;i++)Coach[i]=Paint[i];
    Coach[Mark]=metalFinish({.865f,.218f,.032f},.54f,.18f);
    Coach[Glass]=metalFinish({.012f,.258f,.324f},.57f,.22f);
    Coach[Porcelain]=metalFinish({.677f,.629f,.517f},.53f,.11f);
    for(auto* Mat:Coach)if(!Mat)return nullptr;
    Tram=Car.mount(Owner,Track,Track,Coach,TEXT("PortLighter"));""")
    write(name,s)
