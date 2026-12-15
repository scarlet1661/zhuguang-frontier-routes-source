"""Galley atlas. Keep all interactions, camera state and route source intact."""
def apply(read,write,unit,patch,version):
    def replace_span(s,beg,end,new):
        a=s.index(beg)
        b=s.index(end,a+len(beg))
        return s[:a]+new+'\n'+s[b:]
    name='WayfarerTitle316.inl'
    write(name,patch(read(name),'TitleButtons[TitleIndex],EFocusCause::Navigation','TitleButtons[TitleIndex],EFocusCause::SetDirectly'))
    name='WayfarerStarMap581.inl'
    s=read(name)
    for a,b in [('Yaw=-38','Yaw=156'),('Pitch=32','Pitch=-1'),('FSlateFontInfo(Font,16)','FSlateFontInfo(Font,18)')]:
        assert s.count(a)>=2,a
        s=s.replace(a,b)
    s=patch(s,'FString Id,Name,Body;','FString Id,Name,Body,Sign;float R=12;')
    s=patch(s,'    void Layout(){',unit('atlas_marks.inl')+'\n    void Layout(){')
    s=patch(s,'*610./FMath::Max','*(Camera->Focus.IsEmpty()?1400.:1010.)/FMath::Max')
    s=patch(s,'!Focus&&Camera->Zoom<=1','!Focus&&Camera->Zoom<.995&&Groups.Num()>1')
    s=patch(s,'Camera->Focus.Empty();Camera->Zoom=1.18;', 'Camera->Focus.Empty();Camera->Zoom=1.;')
    s=patch(s,'N.Body=Ports[C.Members[0]].Body;', '''N.Body=Ports[C.Members[0]].Body;
                if(C.Members.Num()==1)N.Name=Ports[C.Members[0]].Name;''')
    s=replace_span(s,'        for(auto& N:Nodes){N.At=Project','        auto Measure=','        FitMarkers(Obstacles);')
    s=replace_span(s,'            const FVector2D Options[]=', '            auto Fits=', '''            const float Gap=FMath::Max(29.f,N.R+17.f);
            const FVector2D Options[]={N.At+FVector2D(Gap,-Size.Y*.5),N.At-FVector2D(Size.X+Gap,Size.Y*.5),
                N.At+FVector2D(-.5*Size.X,Gap),N.At-FVector2D(Size.X*.5,Gap+Size.Y)};''')
    s=patch(s,'            Button(Cluster?', '            const double H=FMath::Max(22.,double(N.R)*.84);\n            Button(Cluster?')
    s=patch(s,'N.At-FVector2D(22,22),{44,44},Click','N.At-FVector2D(H,H),{2.*H,2.*H},Click')
    s=patch(s,' SLATE_END_ARGS()', ' SLATE_ARGUMENT(FStock,Stock) SLATE_END_ARGS()')
    s=patch(s,'const auto D=Args._Data;', '''const auto D=Args._Data;Candidate=S(D,"previewDestinationId");
        for(const FString& Id:TArray<FString>{TEXT("AtlasSun"),TEXT("AtlasNight"),TEXT("AtlasTide"),TEXT("AtlasAnvil"),TEXT("AtlasRelay"),TEXT("AtlasMeadow"),TEXT("Crown")})Plates.Add(Id,Args._Stock(Id));
        ''')
    s=replace_span(s,'        Rect({0,0},{1000,740}', '        return SCompoundWidget::OnPaint(',unit('atlas_paint.inl'))
    write(name,s)
    name='WayfarerNavigation580.inl'
    s=patch(read(name),'.Camera(&NavigationCamera581)','.Camera(&NavigationCamera581).Stock([this](const FString& Id){return PortPhoto(Id);})')
    s=patch(s,'Line(Card,WFEconomy::PortName(Target),28);','ChartWindow(Card,Target,Pending?TEXT("预选"):Target==S(D,"dockedId")?TEXT("停靠港"):TEXT("目的地"));')
    s=patch(s,'WidthOverride(1560).HeightOverride(900)','WidthOverride(1740).HeightOverride(966)')
    write(name,s)
    name='WayfarerWorkbenchColors.h'
    s=patch(read(name),', Action, Aperture };',', Action, Aperture, Quote, Paid };')
    s=patch(s,'            if(Leaf==ELeaf::Desk){','''            if(Leaf==ELeaf::Quote||Leaf==ELeaf::Paid){
                if(Leaf==ELeaf::Paid)wash({{0,SRGB(TEXT("b6dfd2"))},{1,SRGB(TEXT("daeae1"))}},false);
                else wash({{0,SRGB(TEXT("d6d4c5"))},{1,SRGB(TEXT("edeadd"))}},false);
                line(1,0,1,H,Leaf==ELeaf::Paid?Good:Amber,1.f,3.f);
            }else if(Leaf==ELeaf::Desk){''')
    write(name,s)
    name='WayfarerWorkbench298.inl'
    s=patch(read(name),'static FString AtlasName(const FString& Place){','''static FString AtlasName(const FString& Place){
    if(Place.StartsWith(TEXT("Atlas"))||Place==TEXT("Crown"))return Place;''')
    s=replace_span(s,'void AccountTotal(', '// A glance at the next local board',unit('weighbill.inl'))
    s=patch(s,'Line(Mid,Browsing?TEXT("委托"):Continuing?', 'if(!Browsing)Line(Mid,Continuing?')
    s=patch(s,'Mid->AddSlot().AutoHeight().Padding(0,0,0,8)[Groups];','Mid->AddSlot().AutoHeight().Padding(0,1,0,14)[Groups];')
    s=patch(s,'Line(Detail,Browsing?S(Q,"name"):FString(TEXT("委托条款")),28);','''Line(Detail,Browsing?S(Q,"name"):FString(TEXT("委托条款")),28);
        const bool Context=PortStory(Detail,Preview);''')
    s=replace_span(s,'        Row298(Detail,TEXT("货量"),FString::Printf(TEXT("%d U"),I(Q,"units")));',
         '        // A multi-origin offer', '        ExpectedHold(Detail,Q,WFEconomy::Capacity(E),AwayOrders);')
    s=patch(s,'if(AwayOrders&&Preview==TEXT("greenhouse")){PortStory(Detail,Preview);return;}','if(AwayOrders&&Preview==TEXT("greenhouse"))return;')
    s=patch(s,'        Row298(Detail,TEXT("报酬"),CR298(I(Bill,"gross")),WFBenchColor::Text,true);\n        Row298(Detail,TEXT("服务费"),CR298(-I(Bill,"service")),WFBenchColor::Text,true);','')
    s=patch(s,'I(Bill,"net"),B(Q,"settled"));\n        const bool Context=PortStory(Detail,Preview);','I(Bill,"net"),B(Q,"settled"),Bill);')
    write(name,s)
