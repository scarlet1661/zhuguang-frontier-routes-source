const bool red351=!game.Cargo.UsesCustomRig()&&Runtime->Cabin&&Runtime->Cargo;
if(red351)CurrentShip256();
const bool mounted351=red351&&FreightLens252&&FreightLens252->Ready();
auto info351=SNew(SVerticalBox);
info351->AddSlot().AutoHeight().Padding(0,6,0,0)[WatchLabel(why[part],18,WFBenchColor::Text)];
if(part){
    const auto spec=ZGBus::Modules[part];
    info351->AddSlot().AutoHeight().Padding(0,6)[WatchLabel(FString::Printf(TEXT("%s %d kW    %s %d kW    整机 %d kg"),
        spec.kW>0?TEXT("耗电"):TEXT("供电"),FMath::Abs(spec.kW),spec.Heat>0?TEXT("发热"):TEXT("排热"),FMath::Abs(spec.Heat),spec.Kg),17,WFBenchColor::Secondary)];
}
if(mounted351){
    auto finder=SNew(SHorizontalBox);
    finder->AddSlot().FillWidth(1).VAlign(VAlign_Center)[info351];
    finder->AddSlot().AutoWidth().Padding(6,0,0,0)[SNew(SBox).WidthOverride(286.f).HeightOverride(149.f)
        [SNew(SRack351).Lens(FreightLens252).LayoutCode(RigDraft).Place(pos).Deck(true)]];
    Mid->AddSlot().AutoHeight().Padding(0,10,0,0)[finder];
    info351->AddSlot().AutoHeight().Padding(0,4,0,0)
        [WatchLabel(FString::Printf(TEXT("船尾检修台下   ·   %c 位"),TCHAR('A'+pos)),18,WFBenchColor::Amber)];
    if(FreightLens252->Expected351!=before){
        FreightLens252->Expected351=before;FreightLens252->Ready351=-1;
    }
    Right->AddSlot().AutoHeight().HAlign(HAlign_Center).Padding(0,0,0,6)
        [SNew(SBox).WidthOverride(514.5f).HeightOverride(196.f)
            [SNew(SRack351).Lens(FreightLens252).LayoutCode(RigDraft).Place(pos).Deck(false)]];
}else{
    Mid->AddSlot().AutoHeight().Padding(0,6,0,0)[info351];
    Right->AddSlot().AutoHeight().Padding(0,0,0,11)[Fitting248(Hull246(E),FittedKey247(part),part!=0)];
}
