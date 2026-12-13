if(HouseBar&&HouseGreens&&HouseTips){
        // Installation is a working light, never a green commissioning light.
        const float Biological=Running?1.f:Connect?.049f:.008f;
        HouseGreens->SetVectorParameterValue(TEXT("Emission"),FLinearColor(.074f,.151f,.008f)*Biological);
        HouseTips->SetVectorParameterValue(TEXT("Emission"),FLinearColor(.172f,.262f,.011f)*Biological);
        HouseGreens->SetVectorParameterValue(TEXT("Tint"),Running?FLinearColor(.166f,.381f,.063f):FLinearColor(.038f,.069f,.051f));
        HouseTips->SetVectorParameterValue(TEXT("Tint"),Running?FLinearColor(.319f,.548f,.043f):FLinearColor(.077f,.117f,.071f));
        HouseBar->SetVectorParameterValue(TEXT("Emission"),Running?FLinearColor(1.52f,2.39f,.926f):
            Connect?FLinearColor(.755f,.273f,.034f):FLinearColor(.007f,.021f,.041f));
        for(const auto& Weak:HouseWorklights)if(auto* Head=Weak.Get()){
            Head->SetIntensity(Running?518.f:Connect?337.f:9.f);
            Head->SetLightColor(Connect?FLinearColor(1.f,.412f,.173f):FLinearColor(.886f,1.f,.728f));
        }
    }
