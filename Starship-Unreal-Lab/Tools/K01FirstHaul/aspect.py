"""Recess lateral navigation lenses. Hoist intermodal units in distinct paint."""
import re
def install(read,write,unit,patch,version):
    head='WayfarerNearStations.h'
    write(head,patch(read(head),'class UWidgetComponent;','class UWidgetComponent;\n#define WAYFARER_HAS_PIER_SWEEP 1'))
    name='WayfarerHangarSigns.cpp'
    s=read(name)
    # The lateral lens, seal, heel and column are authored together now.
    # Do not put the old louver insert back over this narrower casting.
    for line in ('M.pad(Side>0?Lamp:Frost,0,upper-49,19,89,100,102,3,1);',
                 'double gap=upper-115.-(Heel(i)+28.);'):
        if s.count(line)!=1:raise ValueError('lead-in lens/heel contract changed: '+line)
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
