"""Use one field for the two recess lights and keep the pilot's view clear."""
def apply(read,write,unit,patch,version):
    f='WayfarerFlightVisuals.cpp'
    s=read(f)
    a=s.index('                const float Segment=Passage.Distance*64.f;')
    b=s.index('            }\n            if(L->IsVisible()!=(Incident>',a)
    s=patch(s,s[a:b],'''                const float Segment=FMath::Clamp(Passage.Distance,0.f,1.f)*128.f;
                const int32 At=FMath::Min(FMath::FloorToInt(Segment),127);
                '''+unit('skylight.inl')+'''
                auto ReadWindow=[&](int32 N){
                    return FMath::Lerp(WindowRadiance[N][At],WindowRadiance[N][At+1],Segment-At);
                };
                const int32 Bank=(I&1)*2;
                const float Tint=ReadWindow(Bank+1);
                L->SetLightColor(FMath::Lerp(FLinearColor(.46f,.764f,1.f),FLinearColor(1.f,.625f,.302f),Tint));
                L->SetIntensity((224.f+387.f*Passage.Rate)*ReadWindow(Bank)*Incident);
''')
    s=patch(s,'if(Powered&&Quality&&State.Sheath>0.f&&!R.VesselPlayerRoot.IsValid()&&FieldReturns.IsEmpty())',
              'if(Powered&&Quality&&S0.Transit.Passage.Coupling>.0001f&&!R.VesselPlayerRoot.IsValid()&&FieldReturns.IsEmpty())')
    s=patch(s,'const float Incident=(Powered&&!R.VesselPlayerRoot.IsValid())?2.f*Gain*Passage.Coupling:0.f;',
        'const float Incident=(Powered&&Quality&&!R.VesselPlayerRoot.IsValid())?2.f*Gain*Passage.Coupling:0.f;')
    write(f,s)
    f='WayfarerGameplayStellar.cpp'
    s=read(f)
    s=patch(s,'if(Metres>=1.e9)return FString::Printf(TEXT("直线 %.2f 百万 km"),Metres/1.e9);','''if(Metres>=1.e10)return FString::Printf(TEXT("直线 %.0f 万公里"),Metres/1.e7);
    if(Metres>=1.e8)return FString::Printf(TEXT("直线 %.1f 万公里"),Metres/1.e7);
    if(Metres>=1.e7)return FString::Printf(TEXT("直线 %.2f 万公里"),Metres/1.e7);''')
    write(f,s)
    f='WayfarerKestrelDisplayFace.inl'
    s=read(f)
    s=patch(s,'else Text(30,474,TEXT("当地水平"),23,Marks,196);',
        '''else if(S.Quantum && !S.Interstellar && !S.Distance.IsEmpty())
    Text(30,474,S.Distance,26,Sub,518);
else if(!S.Docked&&!S.Interstellar&&!S.Quantum)Text(30,474,TEXT("当地水平"),23,Marks,196);''')
    s=patch(s,'Text(28,28,TEXT("近程导航"),32,Main,400);','Text(28,28,S.Quantum||S.Interstellar?TEXT("航线"):TEXT("近程导航"),32,Main,400);')
    s=patch(s,'        Text(691,320,S.Distance,26,Sub,301);','        if(!S.Quantum)Text(691,320,S.Distance,26,Sub,301);')
    s=patch(s,'        Text(682,199,S.Distance,30,Main,312);','        if(!S.Quantum&&!S.Interstellar)Text(682,199,S.Distance,30,Main,312);')
    s=patch(s,'        if(S.Eta>=0.)Text(682,276,FString::Printf(TEXT("剩余 %.0f s"),S.Eta),27,Teal,310);','')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    s=patch(s,'if(!UI.ContractDestination.IsEmpty()&&(!AtGlass||UI.ContractDestination!=UI.Destination))',
        'if(!UI.ContractDestination.IsEmpty()&&UI.ContractDestination!=UI.Destination&&(!UI.Docked||!CanDeliverFromHelm()))')
    # The compact line swaps in dynamically. The manual range readouts
    # must return the frame local navigation resumes, even without a rebuild.
    s=patch(s,'                auto Stat=[&](const TCHAR* Caption,','''                auto Slim=[this](){
                    return Runtime.IsValid()&&Runtime->Game&&Runtime->Game->External&&!UI.Docked&&
                        UI.Auto&&UI.DynamicVisible&&UI.Eta>=0&&(UI.Quantum||UI.Interstellar)&&
                        !UI.Approach.StationBerth&&!UI.Fault&&
                        (UI.ContractDestination.IsEmpty()||UI.ContractDestination==UI.Destination);
                };
                auto Strip=Dynamic([this](){
                    FString Note=UI.Mode;
                    if(!UI.Destination.IsEmpty())Note+=TEXT("    ")+UI.Destination;
                    if(UI.Eta>=0)Note+=FString::Printf(TEXT("    %s %d 秒"),UI.Interstellar?TEXT("剩余"):TEXT("距进近"),FMath::CeilToInt(UI.Eta));
                    return Note;
                },21);
                Plate->AddSlot().AutoWidth().VAlign(VAlign_Center)[SNew(SBox).Padding(FMargin(10,3))
                    .Visibility_Lambda([Slim](){return Slim()?EVisibility::HitTestInvisible:EVisibility::Collapsed;})[Strip]];
                auto Stat=[&](const TCHAR* Caption,''')
    s=patch(s,'Plate->AddSlot().AutoWidth().Padding(14,0)[Col];return Col;',
        '''Plate->AddSlot().AutoWidth()[SNew(SBox).Padding(FMargin(14,0))
                        .Visibility_Lambda([Slim](){return Slim()?EVisibility::Collapsed:EVisibility::SelfHitTestInvisible;})[Col]];
                    return Col;''')
    write(f,s)
