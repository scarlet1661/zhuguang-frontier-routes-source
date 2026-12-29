    const bool Live=IsValid(SternView.Get()) && IsValid(SternPixels.Get()) &&
        GetWorld() && GetWorld()->Scene && SternView->GetWorld()==GetWorld() &&
        SternView->IsRegistered() && SternView->IsVisible() &&
        SternView->TextureTarget==SternPixels.Get() && SternPixels->SizeX>0 &&
        SternPixels->SizeY>0 && SternPixels->GameThread_GetRenderTargetResource();
    if(!Live){SternDirty=SternPhase!=-1;SternPhase=-1;SternAge=0.f;return;}
    // Fresh requests only. A restored connection must prime its target again.
    if(SternPhase<0 || (SternPhase>0 && (GFrameCounter-FirstSternFrame>24 || Delta>.35f))){
        SternDirty=true;SternPhase=0;
    }
    if(SternPhase==1 && GFrameCounter>FirstSternFrame){
