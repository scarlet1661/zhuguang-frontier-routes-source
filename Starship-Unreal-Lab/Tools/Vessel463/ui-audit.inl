    Map ShipyardAudit463(const FString& Command){
        RefreshStructure();bool Handled=true;
        if(Command==TEXT("F2"))Handled=WorkbenchInput(EKeys::F2,false);
        else if(Command==TEXT("Esc"))Handled=WorkbenchInput(EKeys::Escape,false);
        else if(Command==TEXT("EnterRepeat"))Handled=WorkbenchInput(EKeys::Enter,true);
        else if(Command==TEXT("Enter"))Handled=WorkbenchInput(EKeys::Enter,false);
        else if(!Command.IsEmpty())Handled=ClickAudit(Command);
        RefreshStructure();List Buttons,Texts;
        for(const auto& P:AuditButtons)if(auto B0=P.Value.Pin())Buttons.Add(V(Make({{"id",P.Key},{"enabled",B0->IsEnabled()}})).Data);
        TFunction<void(TSharedRef<SWidget>)> Walk=[&](TSharedRef<SWidget> Widget){
            if(Widget->GetTypeAsString()==TEXT("STextBlock"))Texts.Add(V(StaticCastSharedRef<STextBlock>(Widget)->GetText().ToString()).Data);
            auto Children=Widget->GetChildren();for(int32 I0=0;I0<Children->Num();I0++)Walk(Children->GetChildAt(I0));
        };Walk(Root.ToSharedRef());
        return Make({{"handled",Handled},{"buttons",Buttons},{"texts",Texts},{"panel",Shipyard463.Read(*Runtime->Game)},{"mode",YardMode463},{"section",DockSection}});
    }
