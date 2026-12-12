"""Fit the envelope and button returns only with the matching material groups installed."""
def stage(here,source,cabin):
    path=source/'WayfarerKestrelHelm.cpp'
    def replace(file,mark,more):
        s=file.read_text('utf8')
        if s.count(mark)!=1:raise ValueError((file,mark))
        file.write_text(s.replace(mark,more),'utf8')
    before='        TArray<UPrimitiveComponent*> Retired;\n        for(const auto& IdVal:A(Plan,"retire"))'
    replace(path,before,(here/'carrier1081.inl').read_text('utf8')+before)
    name='const FString PartName=S(D,"name");'
    replace(path,name,name+'''
                if(auto* Finish=OriginalFinishes.Find(PartName))C->SetMaterial(0,*Finish);''')
    retire='        for(auto* C:Retired)C->SetVisibility(false,false);'
    replace(path,retire,'''        for(const auto& Skin:Skins)Skin.Key->SetWorldLocation(Skin.Value);
'''+retire)
    link='TWeakObjectPtr<UMaterialInstanceDynamic> ReadingLens;'
    replace(source/'WayfarerCabinPresentation.h',link,link+'''
    TWeakObjectPtr<UMaterialInstanceDynamic> PlungerLegends[5];
    float LegendDrive[5]{};
    void SetLegendDrive(int32 J,float Press);''')
    marker='}else if(PartName==TEXT("RouteMinus")||PartName==TEXT("RoutePlus")){'
    replace(path,marker,'}else if(!bInsetLeaves && (PartName==TEXT("RouteMinus")||PartName==TEXT("RoutePlus"))){')
    call='BindCabinKey(S(D,"name"),C);'
    replace(path,call,call+'''
                if(bInsetLeaves)for(int32 J=0;J<5;++J)if(CabinKeys[J].Get()==C){
                    // Inscribed light guides have their own section. Never illuminate the housing.
                    for(int32 Slot=0;Slot<C->GetNumMaterials();++Slot){
                        UMaterialInterface* Mat=C->GetMaterial(Slot);
                        if(Mat && Mat->GetFName()!=TEXT("MI_Cast1038") && Diffuser){
                            PlungerLegends[J]=C->CreateDynamicMaterialInstance(Slot,Diffuser);
                        }
                    }
                    if(!PlungerLegends[J].IsValid() || C->GetNumMaterials()!=2){
                        Status.MissingAssets.Add(PartName+TEXT(":legend"));
                        return;
                    }
                    SetLegendDrive(J,0.f);
                }''')
    before='void AWayfarerCabinPresentation::AdvanceCabinKeys(float Dt)'
    replace(cabin,before,'''void AWayfarerCabinPresentation::SetLegendDrive(int32 J,float Press)
{
    if(auto* Inlay=PlungerLegends[J].Get()){
        const FLinearColor Day=J==1?FLinearColor(1.f,.455f,.126f):J<3?
            FLinearColor(.68f,.809f,.747f):FLinearColor(1.f,.657f,.33f);
        const float Floor=J==1?.094f:J<3?.065f:.016f;
        LegendDrive[J]=Floor+(J<3?.88f:1.24f)*Press;
        Inlay->SetVectorParameterValue(TEXT("SurfaceEmission"),Day*LegendDrive[J]);
    }
}

'''+before)
    after='CabinKeys[J]->SetRelativeLocation(KeyRest[J]-K.Normal*Push);'
    replace(cabin,after,after+'''
        // The contact closes after the mechanical pre-travel, then fades with the return.
        const float t=KeyAge[J];
        if(t>=.024f)SetLegendDrive(J,FMath::SmoothStep(.024f,.057f,t)*(1.f-FMath::SmoothStep(.105f,.239f,t)));''')
    before='FLinearColor(1.05f,.644f,.318f)*ReadingGain'
    replace(cabin,before,'FLinearColor(1.05f,.644f,.318f)*FMath::Pow(ReadingGain,.765f)')
    marker='SampleObj->SetNumberField(TEXT("keyMm"),Deck.KeyReadback(I(D,"probeKey")));'
    replace(source/'HelmInstallAudit.inl',marker,marker+'''
            const int32 LegendIndex=I(D,"probeKey");
            if(LegendIndex>=0 && LegendIndex<5){
                SampleObj->SetNumberField(TEXT("legendPower"),Deck.LegendDrive[LegendIndex]);
            }''')
