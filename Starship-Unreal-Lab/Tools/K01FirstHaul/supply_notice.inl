void AWayfarerWorld::IndicateLoad(const FString& Port,int first,int second){
    auto* Displays=ScaleHeads.Find(Port);
    if(!Displays||Displays->Num()!=2)return;
    for(int i=0;i<2;i++){
        auto* Display=Cast<UProceduralMeshComponent>((*Displays)[i].Get());
        if(!Display)continue;
        const int units=i?second:first;
        if(units>=0&&units<=8&&Display->IsMeshSectionVisible(units))continue;
        for(int u=0;u<=8;u++)Display->SetMeshSectionVisible(u,u==units);
    }
}
void AWayfarerWorld::RouteTrucks(){
    const auto shift=WFBerth::Daybreak::socket(FMath::Clamp(LastOffice,1,3)-2);
    using A=WFBerth::Arcade;
    for(int side=0;side<2;++side){
        const auto run=A::work(side,TransitClock);
        for(int i=0;i<8;++i){
            const int p=8*side+i;
            if(!HallTrucks.IsValidIndex(p))return;
            if(auto* unit=HallTrucks[p].Get()){
                double stretch=1.;
                const FVector anchor=(A::truckAnchor(side,i,run,stretch)-shift)*100.;
                if(!unit->GetRelativeLocation().Equals(anchor,.001))unit->SetRelativeLocation(anchor);
                if(i==4||i==7)unit->SetRelativeScale3D({1.,1.,stretch});
            }
        }
    }
}

void AWayfarerWorld::RefreshWatch(const WFData::Map& State){
    using namespace WFData;
    const auto E=M(State,"economy");
    const auto dispatch=M(E,"dispatch"),store=M(dispatch,"observe"),supply=M(dispatch,"ticket");
    const int water=Has(E,"dispatch")?I(store,"water"):1;
    const int meals=Has(E,"dispatch")?I(store,"food"):1;
    const int kits=Has(E,"dispatch")?I(store,"medicine"):1;
    const int shifts=FMath::Min3(water,meals,kits);
    FString delivery;
    if(S(supply,"order")==TEXT("relief") && S(supply,"dest")==TEXT("relay") && B(supply,"signed"))
        delivery=FString::Printf(TEXT("收货台　入库 %d / %d U"),I(supply,"posted"),I(supply,"total"));
    else if(shifts>2)delivery=TEXT("值班物资充足　整批暂缓");
    else if(!shifts)delivery=TEXT("值班物资短缺　等补给船");
    else delivery=TEXT("补给船接洽处　转运厅");
    const auto text=FString::Printf(TEXT("远望观测组　余量 %d 班\n净水 %d　口粮 %d　药包 %d\n%s"),shifts,water,meals,kits,*delivery);
    if(WatchMessage==text||!StationNotice||!HangarFont)return;
    FSlateFontInfo Typeface(HangarFont,121);Typeface.TypefaceFontName=TEXT("Medium");
    StationNotice->SetSlateWidget(SNew(SBorder).BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
        .BorderBackgroundColor(FLinearColor(.0072,.0254,.0278,1)).Padding(FMargin(39,19))
        [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)
        [SNew(STextBlock).Font(Typeface).Text(FText::FromString(text)).Justification(ETextJustify::Center)
         .ColorAndOpacity(FLinearColor(.777f,.834f,.744f,1))]]);
    StationNotice->RequestRedraw();WatchMessage=text;
}
