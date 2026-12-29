static FString Sector(const FString& Id){
    const auto* Place=WFCatalog::FindPlace(Id);
    return Place?Place->Name:FString(TEXT("航行中"));
}
FString Details(AWayfarerGameRuntime* Actor){
    const auto& G=*Actor->Game;
    const auto Ops=Recent(Actor).Ops;
    const FString Place=Sector(G.Flight.State.Dock);
    const FString Location=G.Started?Place:FString(TEXT("开始界面"));
    const FString Seat=!G.Started?TEXT(""):Actor->Player&&Actor->Player->External?TEXT(" · 船外视角"):
        Actor->Player&&Actor->Player->Seated?TEXT(" · 驾驶座"):TEXT(" · 步行");
    auto Action=[](const FString& Cmd)->FString{
        if(Cmd==TEXT("travel"))return TEXT("航行");
        if(Cmd==TEXT("stop"))return TEXT("制动");
        if(Cmd==TEXT("external"))return TEXT("切换视角");
        if(Cmd==TEXT("guide"))return TEXT("导览");
        if(Cmd==TEXT("log"))return TEXT("日志");
        if(Cmd==TEXT("flashlight"))return TEXT("手电");
        if(Cmd==TEXT("resume"))return TEXT("继续");
        if(Cmd==TEXT("pause"))return TEXT("暂停");
        if(Cmd==TEXT("interact"))return TEXT("交互");
        if(Cmd==TEXT("close"))return TEXT("关闭");
        return TEXT("面板");
    };
    TArray<FString> Labels;
    for(auto& Op:Ops)Labels.Add(Action(Op));
    return Location+Seat+(Labels.IsEmpty()?FString():FString(TEXT("     /     "))+FString::Join(Labels,TEXT("  →  ")));
}
