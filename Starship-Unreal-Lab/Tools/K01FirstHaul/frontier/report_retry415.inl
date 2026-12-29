void Select(const FString& Id,FIntRect Area,bool Omit){
    Target=Id;Selection=Area;TextOnly=Omit;
}
// Retry from the *original* capture when report.json could not be replaced.
// Keep compressed camera pixels in memory for this one report only. Never
// store a second, uncropped copy on disk or infer state from a prior report.
static FString CaptureId;
static TArray64<uint8> CapturePng;
static void ReleaseCapture(const FString& Id){
    if(Id==CaptureId){CaptureId.Empty();CapturePng.Empty();}
}
static bool SavePicture(const FString& Folder,const FString& Id,const Map& Record){
    if(!B(Record,"screenshotAvailable"))return true;
    if(Target!=Id)return false;
    auto& Files=IFileManager::Get();
    const auto Shot=Folder/TEXT("screenshot.png");
    const auto R=Selection;
    const bool Whole=!R.Width()&&!R.Height();
    if(CaptureId!=Id){
        if(!TextOnly&&Whole)return Files.FileSize(*Shot)>0;
        CapturePng.Empty();
        if(!FFileHelper::LoadFileToArray(CapturePng,*Shot)||CapturePng.IsEmpty())return false;
        CaptureId=Id;
    }
    if(TextOnly){
        if(Files.FileExists(*Shot)&&!Files.Delete(*Shot,true,false,true))return false;
        Set(Record,"screenshotAvailable",false);return true;
    }
    const auto Temp=Folder/TEXT("crop.pending");
    if(Whole){
        return FFileHelper::SaveArrayToFile(CapturePng,*Temp)&&Files.Move(*Shot,*Temp,true,false,false,true);
    }
    FImage Frame;
    if(!FImageUtils::DecompressImage(CapturePng.GetData(),CapturePng.Num(),Frame)||
        Frame.Format!=ERawImageFormat::BGRA8||Frame.NumSlices!=1||
        R.Min.X<0||R.Min.Y<0||R.Width()<1||R.Height()<1||R.Max.X>Frame.SizeX||R.Max.Y>Frame.SizeY)return false;
    TArray64<FColor> Out;
    Out.SetNumUninitialized(int64(R.Width())*R.Height());
    for(int32 Y=0;Y<R.Height();++Y)FMemory::Memcpy(Out.GetData()+int64(Y)*R.Width(),
        Frame.AsBGRA8().GetData()+int64(Y+R.Min.Y)*Frame.SizeX+R.Min.X,int64(R.Width())*sizeof(FColor));
    TArray64<uint8> Png;
    if(!FImageUtils::CompressImage(Png,TEXT("png"),FImageView(Out.GetData(),R.Width(),R.Height()))||
       !FFileHelper::SaveArrayToFile(Png,*Temp)||!Files.Move(*Shot,*Temp,true,false,false,true))return false;
    Set(Record,"cropPx",Array({R.Min.X,R.Min.Y,R.Width(),R.Height()}));return true;
}
