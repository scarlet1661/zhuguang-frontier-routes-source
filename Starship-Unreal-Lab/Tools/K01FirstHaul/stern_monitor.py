"""The right load repeater has a second purpose while backing into port.
Screens are physical. No viewport HUD, camera blend, or pre-recorded inset.
"""
def install(read,write,unit,patch):
    f='WayfarerCabinPresentation.h'
    s=patch(read(f),'class UTextureRenderTarget2D;','class UTextureRenderTarget2D;\nclass USceneCaptureComponent2D;')
    k='    TMap<FString,FHelmLCD> HelmLCDs;'
    write(f,patch(s,k,k+'''
    UPROPERTY(Transient) TObjectPtr<USceneCaptureComponent2D> SternView;
    UPROPERTY(Transient) TObjectPtr<UTextureRenderTarget2D> SternPixels;
    uint64 FirstSternFrame=0;
    float SternAge=0;
    int32 SternPhase=0;
    bool SternDirty=false;
    void SampleStern(const FWayfarerGameplay&,const WFUI225::FSnapshot&,float);'''))
    f='WayfarerCabinPresentation.cpp'
    k='#include "Engine/TextureRenderTarget2D.h"'
    s=patch(read(f),k,k+'\n#include "Components/SceneCaptureComponent2D.h"')
    k='WFUI225::FSnapshot AWayfarerCabinPresentation::ApplyInstruments('
    s=patch(s,k,unit('stern_eye.inl')+'\n'+k)
    k='    const int InstrumentCount=HelmModuleCount>0?4:3;'
    s=patch(s,k,'    SampleStern(Game,Projection,Delta);\n'+k)
    k='if(Surface.Instrument->Update(Projection,Value))W->RequestRedraw();'
    s=patch(s,k,'''const bool Video=J==2 && Surface.Instrument->Aft(SternPhase==2?SternPixels.Get():nullptr,SternDirty);
            if(Surface.Instrument->Update(Projection,Value)||Video)W->RequestRedraw();''')
    write(f,s)
    f='WayfarerInstrument225.h'
    k='    static FString KestrelReadout('
    s=patch(read(f),k,'''    FSlateBrush Stern;
    bool Aft(UObject* Video,bool Dirty){
        if(Stern.GetResourceObject()==Video && !Dirty)return false;
        Stern.DrawAs=ESlateBrushDrawType::Image;
        Stern.ImageSize=FVector2D(448,304);
        // Like a backing mirror, port stays on the pilot's left.
        Stern.Mirroring=ESlateBrushMirrorType::Horizontal;
        Stern.SetResourceObject(Video);
        Invalidate(EInvalidateWidgetReason::Paint);
        return true;
    }
'''+k)
    k='        if(Flightdeck && (Index==1 || Index==3 || Index==2 && !S.Cold'
    s=patch(s,k,'''        if(Flightdeck && Index==2 && !S.Cold && Stern.GetResourceObject()){
            Box(0,0,1024,70,Ink(TEXT("19262b")));
            Text(38,35,TEXT("后视"),46,Main,258);
            Text(976,35,FString::Printf(TEXT("%d / %d U"),S.Units,S.Capacity),37,Sub,415,true);
            FSlateDrawElement::MakeBox(Out,Layer++,Geo(16,79,992,418),&Stern,ESlateDrawEffect::None,FLinearColor::White);
            // Centre ticks are fixed to the hull, never to the eventual berth.
            for(const int32 Y:{80,478}){
                Box(496,Y,32,18,Bg);
                Box(506,Y,12,18,Teal);
            }
            return Layer;
        }
'''+k)
    write(f,s)
