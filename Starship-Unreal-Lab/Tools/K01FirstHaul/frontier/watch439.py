"""T0042: release only the shelf space already filled by the pilot.

A district shift that falls between two handoffs carries its actual receipt
offset. Old (untagged) lines keep the original service even across a save /
load, and no such boundary is folded into an adjacent run of ordinary shifts.
"""
def install(change,read,unit):
    projection='static bool shift(const Map& E,int requested,ZGHistory363::Archive* trail363=nullptr,int line363=0){'
    change('Economy.cpp',
      ('int aid,bool timed=false){','int aid,bool timed=false,int posted439=0){'),
      ('for(auto key:bin)local=FMath::Min(local,6-I(r,key)-held(E));',
       '''for(int i=0;i<3;++i){
                // Dispatch::receive posts the three lines in manifest order.
                const int reserved=held(E)-span(0,posted439,i*4,i*4+4);
                local=FMath::Min(local,6-I(r,bin[i])-reserved);
            }'''),
      (projection,'''static int offset439(const Map& E,int t){
    if(t%9||!Dispatch::held(E))return 0;
    const auto bill=Dispatch::ticket(E);
    const int delivered=I(bill,"posted");
    return B(bill,"signed")&&I(bill,"total")==12&&(delivered==4||delivered==8)?delivered:0;
}
'''+projection.replace('line363=0','line363=0,int posted439=0')),
      ('Dispatch::turn(E,requested/3-1,true,missing-Remaining(E),true);',
       'Dispatch::turn(E,requested/3-1,true,missing-Remaining(E),true,posted439);'),
      ('Dispatch::turn(view,turn-1,true,brought,true);',
       'Dispatch::turn(view,turn-1,true,brought,true,District::offset439(view,turn*3));'),
      ('    auto expected=line(t,n);','''    auto expected=line(t,n);
    int posted439=0;
    if(Has(item,"watch_posted")){
        posted439=offset439(E,t);
        if(n!=1||!posted439)return false;
        Set(expected,"watch_posted",posted439);
    }'''),
      ('if(!shift(E,x,trail363,line363))','if(!shift(E,x,trail363,line363,posted439))'),
      ('if(!District::shift(E,t))return false;',
       '''const int posted439=District::offset439(E,t);
    if(!District::shift(E,t,nullptr,0,posted439))return false;'''),
      ('if(!carried&&rows.Num()>0){','if(!carried&&!posted439&&rows.Num()>0){'),
      ('I(prior,"count")<60&&!Has(prior,"rescue"))','I(prior,"count")<60&&!Has(prior,"rescue")&&!Has(prior,"watch_posted"))'),
      ('auto posted=District::line(t,n);','''auto posted=District::line(t,n);
    if(posted439)Set(posted,"watch_posted",posted439);'''),
      ('if(S(last,"kind")!=TEXT("district_shift")||n<=old||n>60||','if(S(last,"kind")!=TEXT("district_shift")||Has(last,"watch_posted")||n<=old||n>60||'))
