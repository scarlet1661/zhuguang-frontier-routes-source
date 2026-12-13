"""HALL111 return. Split freight and passenger head, receiving and
commissioning work, distinguish dormant and live photozones in neutral light."""
def install(read,write,unit,patch,version):
    f='WayfarerHangarSigns.cpp'
    s=read(f)
    s=patch(s,'void refit(){\n        carrier();',unit('shuttle.inl')+'\n    void refit(){\n        carrier();')
    s=patch(s,'if(Route==0)stairs();\n        else if(Route==1)workbench();',
         '''if(Route==0){if(Hand>0.)stairs();else embark();}
        else if(Route==1){if(Hand>0.)workbench();else spares();}''')
    s=patch(s,'const bool mounted=order==0||k%6>1;',
            'const bool mounted=order==0||(order==1?k%6>1:(k>=13&&k<=17));')
    s=patch(s,'A-X*(.162+.039*Hand)+Z*.087',
            'A-X*(order==0?.293:order==1?-.151:-.162)+Z*(order==2?.037:.109)')
    s=patch(s,'const V3 receiver=C+N*(order==0?', 'if(order!=2){\n        const V3 receiver=C+N*(order==0?')
    s=patch(s,'torus(receiver+N*.246,N,.176,.047,.038,20,Lamp);',
              'torus(receiver+N*.246,N,.176,.047,.038,20,Lamp);\n        }')
    s=patch(s,'j==4&&k%6==2?Edge:Porcelain',
              '(j==4&&k%6==2)||(k%7==0&&j<=2)?Edge:Porcelain')
    s=patch(s,'.649f,.724f,.714f},.32f,.518f,{.093f,.159f,.186f}',
            '.496f,.558f,.546f},.388f,.591f,{.024f,.049f,.066f}')
    s=patch(s,'heat?760.f:bay?857.f:608.f','heat?654.f:bay?637.f:381.f')
    s=patch(s,'Running?608.f:Connect?431.f:231.f','Running?381.f:Connect?339.f:267.f')
    s=patch(s,'.105f,.174f,.245f','.176f,.221f,.265f')
    s=patch(s,'1.52f,2.39f,.926f):','1.12f,1.43f,.897f):')
    s=patch(s,'{1.52f,2.39f,.926f}', '{1.12f,1.43f,.897f}')
    for a,b in [('.074f,.151f,.008f','.012f,.036f,.004f'),('.172f,.262f,.011f','.064f,.078f,.007f'),
                ('.166f,.381f,.063f','.11f,.254f,.043f'),('.319f,.548f,.043f','.248f,.382f,.067f')]:
        assert s.count(a)==2,(a,s.count(a))
        s=s.replace(a,b)
    # Split normal at the main rib, the tip tends toward the light.
    s=patch(s,'(Z*.385-D+.56*c).GetSafeNormal();',
              '(Z*.15-D+.78*c).GetSafeNormal();')
    s=patch(s,'auto leaf=[&](V3 b0,V3 b1,V3 b2,V3 b3){',
            'auto leaf=[&](V3 b0,V3 b1,V3 b2,V3 b3,double tipLight){\n                    const auto direction=(normal+Z*tipLight).GetSafeNormal();')
    s=patch(s,'b3*100.,normal);','b3*100.,direction);')
    s=patch(s,'b3*100.,-normal);','b3*100.,-direction);')
    s=patch(s,'leaf(root,m,a1,a0);leaf(m,n,a2,a1);leaf(n,tip,a3,a2);',
            'leaf(root,m,a1,a0,-.345);leaf(m,n,a2,a1,.109);leaf(n,tip,a3,a2,.83);')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    s=patch(s,'const FString& Selected,bool AtLift=false){',
              'const FString& Selected,bool AtLift=false,const FString& NewPlace=FString()){')
    s=patch(s,'if(S(G.Session.OrderOffer(Selected),"destination")==TEXT("relay"))',
              'if((NewPlace.IsEmpty()?S(G.Session.OrderOffer(Selected),"destination"):NewPlace)==TEXT("relay"))')
    s=patch(s,'PortStory(Body,S(Active,"id"));','PortStory(Body,S(Active,"id"),false,Place);')
    write(f,s)
    f='WayfarerWorldReference.cpp'
    s=patch(read(f),'density*exposure*(.56+.61*V)','density*exposure*(.612+.827*V)')
    write(f,s)
