"""The outward half of a flight. Both the renderer and the shadow pass consume
the same bents. Keep already released charts and their builders reproducible."""
import re

def recast(s,patch,unit):
    s=patch(s,'    void build(){science();wing();hubCity();}',unit('relay_imager.inl')+
                    '\n    void build(){science();wing();hubCity();outboardReceiver();}')
    a='    void build(){\n        // Two-tier tie'
    s=patch(s,a,unit('estuary.inl')+'\n    void build(){\n        terrace();\n        // Two-tier tie')
    lo=s.index('hull(HardSteel,b,p(52.,y-13.,14.)')
    hi=s.index('V3 last=a-Z*7.;',lo)
    s=s[:lo]+s[hi:]
    s=patch(s,'    void services(){',unit('bascule.inl')+'\n    void services(){\n        arcade();')
    # The right-hand bearing has a new double arch. Retain the second
    # chord on the cargo side only. Carry the gallery on the springers.
    s=patch(s,'auto heel=low+a-Z*(w?6.:24.);','''if(!w){
                    V3 last=low+a;
                    for(auto pt:{rise+a,reach+a,ahead+a,stop+a*.89}){
                        const V3 d=(pt-last).GetSafeNormal();
                        spun(HardSteel,last+Z*5.,pt+Z*5.,1.24,1.24,9);
                        spun(Porcelain,last+Z*5.54,pt+Z*5.54,.88,.88,10);
                        hull(Edge,last-Z*6.42,pt-Z*6.42,Y,2.81,2.28,2.81,2.18);
                        for(int k=0;k<4;k++){
                            V3 x=last+(pt-last)*((k+.46)/4.);
                            spun(Primer,x+Z*5.27-d*.83,x+Z*5.27+d*.83,1.47,1.48,9);
                        }
                        last=pt;
                    }
                    continue;
                }
                auto heel=low+a-Z*6.;''')
    return s

def survey(text):
    text=text.replace('if(group>=2)f.offset=f.offset+V3(5500.,0.,0.);',
                      'if(group>=2)f.offset=f.offset+V3(group==4?11000.:5500.,0.,0.);')
    text=text.replace('sun=(f.group>=2?', 'sun=(f.group==4?Vec{.283068f,.567849f,.772930f}:f.group>=2?')
    text=text.replace('tris.push_back({at(0),at(1),at(2)});',
          'if(group!=4||(k!=Glass && k!=Mark))tris.push_back({at(0),at(1),at(2)});')
    charts=[('RelayEquipment',0,3220,75),('Mooring',3220,4120,332),
            ('HavenDistrict',4120,7060,70),('HavenPiers',7060,7728,123)]
    for i,(key,y,z,d) in enumerate(charts):
        cmd=f'insert(M,{i},{y},{z},{d},"{key}");'
        text,n=re.subn(r'insert\(M,'+str(i)+r',[0-9,]+"'+key+r'"\);',cmd,text)
        assert n==(2 if i<2 else 1)
    return text.replace(cmd,cmd+'''
    }{  Metal M;WFCultivationArc w(M);w.build();
        insert(M,4,7728,8192,90,"SunHouse");''')
