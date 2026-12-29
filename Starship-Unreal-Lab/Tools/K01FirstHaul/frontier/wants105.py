"""Every port says how long a good lasts there, and whether it is goods or ships that are missing. Shown only, nothing is saved."""
import hashlib

OLD='809152851faf263f6511522a3f4a8f1974074a7cbcdc8a87270d1522cfafabbb'
ANCHOR='\nbool ReserveFreight(const Map& E,const Map& T){'
INCLUDE='#include "WayfarerEconomy.h"\n'

def install(change,read,unit):
    change('Economy.cpp',(ANCHOR,'\n'+unit('wants105.inl')+ANCHOR[1:]))
    change('ClientHUD.cpp',(INCLUDE,INCLUDE+'namespace WFEconomy {WFData::Map DistrictWord(const WFData::Map& E,const FString& here,const FString& port,const FString& good,int load,int bought=0);}\n'))
    wb=read('WayfarerWorkbench298.inl')
    a=wb.index('void OtherDocks(')
    old=wb[a:wb.index('void TradeAmount298(',a)]
    # The panel is replaced as a whole. If somebody has worked on it since, stop here instead of undoing it.
    if hashlib.sha256(old.encode()).hexdigest()!=OLD:raise ValueError('OtherDocks has changed')
    change('Workbench298.inl',(old,unit('docks105.inl')),
        ('if(wire)OtherDocks(item,e,id);','if(wire)OtherDocks(item,e,id,sell?0:test);'))
