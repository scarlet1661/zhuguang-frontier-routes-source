auto *PrimerStock=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_Structural.M_Structural"));
    if(!PrimerStock)return nullptr;
    auto metalFinish=[&](FLinearColor C,float Rough,float IsMetal,FLinearColor Lit=FLinearColor::Black){
        auto D=UMaterialInstanceDynamic::Create(PrimerStock,&Owner);
        D->SetVectorParameterValue(TEXT("Tint"),C);
        D->SetVectorParameterValue(TEXT("Emission"),Lit);
        D->SetScalarParameterValue(TEXT("Roughness"),Rough);
        D->SetScalarParameterValue(TEXT("Metallic"),IsMetal);
        return D;
    };
    UMaterialInterface* Paint[Count]={
        metalFinish({.009f,.013f,.016f},.71f,.22f),
        metalFinish({.045f,.055f,.062f},.53f,.48f),
        metalFinish({.146f,.175f,.168f},.62f,.17f),
        metalFinish({.464f,.437f,.369f},.54f,.13f),
        metalFinish({.249f,.254f,.244f},.41f,.59f),
        metalFinish({.714f,.288f,.054f},.5f,.13f),
        metalFinish({.014f,.073f,.087f},.24f,.41f,{.008f,.021f,.027f}),
        metalFinish({.70f,.51f,.24f},.37f,.12f,{2.65f,1.54f,.58f}),
        metalFinish({.453f,.62f,.63f},.43f,.13f,{.633f,.914f,.941f})
    };
