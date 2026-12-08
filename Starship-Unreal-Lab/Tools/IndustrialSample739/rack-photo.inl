 // Photograph the existing wall in the same process, at the same exposure and eye.
 if(View<2 && !StockDone)
 {
     if(StockWarm==0)SampleRack->SetVisibility(false);
     ++StockWarm;
     if(StockWarm<90)return {};
     const FString File=Directory/(View==0?TEXT("entry-stock.png"):TEXT("counter-stock.png"));
     if(StockWarm==90)
     {
         FScreenshotRequest::RequestScreenshot(File,true,false);
         return {};
     }
     if(IFileManager::Get().FileSize(*File)<=1024)
     {
         if(StockWarm>300){Check(TEXT("industrial stock photograph completes"),false);return End(false);}
         return {};
     }
     SampleRack->SetVisibility(true);
     StockDone=true;
 }
