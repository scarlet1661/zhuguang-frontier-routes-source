"""Range three follows the same economy snapshot as the inspection walkway.
Retain adjacent ranges in production; a delivered pump does not start a harvest.
"""
def install(read,write,unit,patch,version):
    f='WayfarerWorld.h'
    token='    void ReportFarm(const FString& Phase);'
    s=patch(read(f),token,token+'''
    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> ThirdGrow;
    UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> ThirdCurtain;
    void ShadeRange(const FString& Phase);
    void BindRange(UMaterialInstanceDynamic* Leaf,UMaterialInstanceDynamic* Filter);''')
    write(f,s)
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'        metalFinish({.692f,.407f,.049f},.579f,.124f),',
        '        facing(Owner,{.074f,.145f,.156f},{.004f,.016f,.018f},.4f,.26f,.64f),')
    k='    Metal M;WFCultivationArc Batch(M);Batch.build();'
    s=patch(s,k,'''    Owner.BindRange(CastChecked<UMaterialInstanceDynamic>(Paint[Frost]),
                    CastChecked<UMaterialInstanceDynamic>(Paint[Mark]));
'''+k)
    token='void AWayfarerWorld::ReportFarm(const FString& Phase){'
    s=patch(s,token,'''// Range batches are rebuilt when a district streams back in. Always
// re-read the last authoritative phase; commissioning is not production.
void AWayfarerWorld::BindRange(UMaterialInstanceDynamic* Leaf,UMaterialInstanceDynamic* Filter){
    ThirdGrow=Leaf; ThirdCurtain=Filter; ShadeRange(GreenhousePhase);
}

void AWayfarerWorld::ShadeRange(const FString& Phase){
    if(!ThirdGrow||!ThirdCurtain)return;
    const bool Live=Phase==TEXT("recovered"), Maintenance=Phase==TEXT("restoring");
    ThirdGrow->SetVectorParameterValue(TEXT("Tint"),Live?FLinearColor(.46f,.47f,.109f):
        Maintenance?FLinearColor(.201f,.142f,.056f):FLinearColor(.066f,.109f,.084f));
    ThirdGrow->SetVectorParameterValue(TEXT("Emission"),Live?FLinearColor(.563f,.469f,.105f):
        Maintenance?FLinearColor(.212f,.077f,.011f):FLinearColor(.005f,.013f,.014f));
    ThirdCurtain->SetVectorParameterValue(TEXT("Tint"),Maintenance?FLinearColor(.223f,.14f,.079f):FLinearColor(.054f,.121f,.134f));
    ThirdCurtain->SetVectorParameterValue(TEXT("Emission"),Maintenance?FLinearColor(.105f,.039f,.005f):FLinearColor(.004f,.016f,.018f));
    ThirdCurtain->SetScalarParameterValue(TEXT("Opacity"),Live?.0f:Maintenance?.51f:.88f);
}
'''+token+'''
    ShadeRange(Phase);''')
    write(f,s)
