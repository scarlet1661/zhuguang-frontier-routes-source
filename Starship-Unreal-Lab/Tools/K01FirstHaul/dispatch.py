"""From the dawn orbit to the same port cast into the Red Kestrel mess wall."""
def install(read,write,unit,patch,version):
    name='WayfarerKestrelHelm.cpp'
    key='if(auto* Finish=OriginalFinishes.Find(PartName))C->SetMaterial(0,*Finish);'
    block='''
// Only the flat inset's old base stock. Leave the shared backing, soft side,
// vent and folded trim in the original material slots.
if(PartName==TEXT("forward bulkhead") && C->GetStaticMesh()->GetFName()==TEXT("SM_forward_bulkhead_397910a")){
    for(int32 Glaze=0;Glaze<C->GetNumMaterials();++Glaze){
        const auto* Existing=C->GetMaterial(Glaze);
        if(!Existing||Existing->GetFName()!=TEXT("MI_Ivory1036"))continue;
        if(auto* UnderGlass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPrint/M_Haven.M_Haven"))){
            C->SetMaterial(Glaze,UnderGlass);
        }else{
            Status.MissingAssets.Add(TEXT("M_Haven"));
            UE_LOG(LogTemp,Error,TEXT("Missing forward mess wall glaze"));
        }
    }
}
'''
    write(name,patch(read(name),key,key+'\n'+block))
    name='WayfarerRuntime.cpp'
    s=read(name)
    s=patch(s,'static FSlateBrush Brush;', '''static FSlateBrush Brush;
    static TStrongObjectPtr<UTexture2D> Harbour;
    static FSlateBrush Wheel;''')
    a=s.index('Art.Reset(FImageUtils::ImportFileAsTexture2D')
    b=s.index('LetterTexture.Reset(FImageUtils::ImportFileAsTexture2D',a)
    s=s[:a]+'''Art.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/FirstHaulPrint/T_Eclipse.T_Eclipse")));
        Harbour.Reset(LoadObject<UTexture2D>(nullptr,TEXT("/Game/FirstHaulPrint/T_Crown.T_Crown")));
        if(!Art.IsValid()||!Harbour.IsValid()){
            Harbour.Reset();Art.Reset();UE_LOG(LogTemp,Error,TEXT("Missing departure chart"));return;
        }
        '''+s[b:]
    s=patch(s,'if(!LetterTexture.IsValid()){Art.Reset();','if(!LetterTexture.IsValid()){Harbour.Reset();Art.Reset();')
    s=patch(s,'Brush.ImageSize=FVector2f(1280,720);','''Brush.ImageSize=FVector2f(2048,1152);
        Wheel.SetResourceObject(Harbour.Get());Wheel.DrawAs=ESlateBrushDrawType::Image;Wheel.ImageSize=FVector2f(1536,1024);''')
    s=patch(s,'Art.Reset();Viewport.Reset();','Art.Reset();Wheel.SetResourceObject(nullptr);Harbour.Reset();Viewport.Reset();')
    s=patch(s,'const FVector2f Focus(1007,401);','const FVector2f Focus(1007,337);')
    s=patch(s,'(1.f+.12f*Ease(T))','(1.f+.08f*Ease(T)+.015f*(1.f-FMath::Cos(.34f*Move)))')
    s=patch(s,'reveal(P)*(.22f+.60f*S.Light)','reveal(P)*(.11f+.28f*S.Light)*(1.f-Window(P.Y,.0f,512.f))')
    s=patch(s,'Cyan(137,198,189),Amber(239,192,117)','Cyan(167,204,225),Amber(255,201,133)')
    s=patch(s,'for(float R:{115.f,207.f,303.f,398.f})','for(float R:{322.f,459.f,470.f})')
    s=patch(s,'.96f*X-.38f*Y,.20f*X+.62f*Y','.964f*X-.28f*Y,.26f*X+.56f*Y')
    s=patch(s,'{{685,574},{806,489},{921,476},Focus,{1118,365},{1189,279},{1312,218}}',
              '{{462,405},{571,339},{678,332},{758,369},{931,376},Focus,{1285,123}}')
    s=patch(s,'Move*170.f+Dist[1]','Move*111.f+Dist[1]')
    s=patch(s,'Cyan,.65f*Ink','Cyan,.44f*Ink')
    a=s.index('            auto Target=project(Focus')
    b=s.index('            const float Brand=',a)
    s=s[:a]+unit("first_folio.inl")+'\n'+s[b:]
    write(name,s)
