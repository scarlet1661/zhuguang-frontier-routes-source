"""T0014. Mount optional stowage on its source fittings; no interaction proxy."""
def install(change,read,unit):
    # Keep the tested tray codec; the bench uses the existing name-keyed finish bank.
    body=unit('galley_wire338.inl').split('static UProceduralMeshComponent* Make(')[0]
    def once(a,b):
        nonlocal body
        if body.count(a)!=1:raise ValueError('galley codec no longer compatible: '+a[:56])
        body=body.replace(a,b)
    once('namespace WFTray338 {','namespace WFKits431 {')
    once('/*PANELS338*/',unit('fittings_cast431.inl'))
    once('float Distance){','''float Distance,
        const TMap<FName,UMaterialInterface*>* Stock431){
    auto Finish431=[&](const FPanel& Q)->UMaterialInterface*{
        if(Q.SourceSlot<0)return Stock431?Stock431->FindRef(FName(Q.Expected)):nullptr;
        if(Stock431||Q.SourceSlot>=Source.GetNumMaterials())return nullptr;
        return Source.GetMaterial(Q.SourceSlot);
    };''')
    once('''        if(!Source.GetStaticMesh()||Part.SourceSlot>=Source.GetNumMaterials())return nullptr;
        auto* Base=Source.GetStaticMesh()->GetMaterial(Part.SourceSlot);
        if(!Base||Base->GetFName()!=FName(Part.Expected)||!Source.GetMaterial(Part.SourceSlot))return nullptr;''',
         '''        if(!Source.GetStaticMesh()||!Finish431(Part))return nullptr;''')
    once('Source.GetMaterial(L.SourceSlot)','Finish431(L)')
    once('Tailored->SetCastShadow(Shadows);','Tailored->SetCastShadow(Shadows);\n    Tailored->LightingChannels=Source.LightingChannels;')
    tag='namespace ZGBench100 {'
    stand='    stock->SetVisibility(false);\n    stock->SetHiddenInGame(true);'
    table='                if(S(D,"name")==TEXT("WheelPage")){MessDatum=Rack;WheelPage=C;}'
    change("KestrelHelm.cpp",(tag,body+'}\n'+tag),
        (stand,stand+'''
    if(!WFKits431::Bind(owner,*stock,WFKits431::LeadLayout,WFKits431::LeadText,WFKits431::LeadBytes,
         FName(TEXT("K01.Kit431.Lead")),stock->CastShadow,stock->CachedMaxDrawDistance,&finishes)){
        UE_LOG(LogTemp,Error,TEXT("K01 maintenance leads not mounted"));
    }
    if(!WFKits431::Bind(owner,*stock,WFKits431::SpareLayout,WFKits431::SpareText,WFKits431::SpareBytes,
         FName(TEXT("K01.Kit431.Spare")),stock->CastShadow,stock->CachedMaxDrawDistance,&finishes)){
        UE_LOG(LogTemp,Error,TEXT("K01 reserve filter not mounted"));
    }'''),
        (table,'''                if(PartName==TEXT("Dining") &&
                   (C->GetStaticMesh()->GetFName()!=TEXT("SM_Dining_dd2e0a1") ||
                     !WFKits431::Bind(*this,*C,WFKits431::DrinkLayout,WFKits431::DrinkText,WFKits431::DrinkBytes,
                         FName(TEXT("K01.Kit431.Drink")),CastShadow,float(CullCm),nullptr))){
                    Status.MissingAssets.Add(TEXT("Dining-stowage"));
                    UE_LOG(LogTemp,Error,TEXT("K01 dining flask not mounted"));
                }
'''+table))

def observer(hud,patch,unit):
    return patch(hud,'    O::State(Packet);',unit('frontier/fittings_watch431.inl')+'    O::State(Packet);')
