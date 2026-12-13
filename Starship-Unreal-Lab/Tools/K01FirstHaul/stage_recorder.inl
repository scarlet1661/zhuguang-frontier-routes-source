// Built in the observation twin only. The hands-off path has no disk or network command listener.
// The runner owns an anonymous, session-local mapping. The application can only emit its OWN
// Slate swapchain and main audio submix. No screen grab, OS input, or system audio API.
#include "AudioDevice.h"
#include "WayfarerWorld.h"
#include "WayfarerFlightVisuals.h"
#include "Components/RectLightComponent.h"
#include "WayfarerNearStations.h"
#include "Components/StaticMeshComponent.h"
#include "ISubmixBufferListener.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "GameFramework/PlayerController.h"
#include "InputKeyEventArgs.h"
#include "GenericPlatform/GenericPlatformInputDeviceMapper.h"
#include "Rendering/SlateRenderer.h"
#include "EngineUtils.h"
#include "Engine/DirectionalLight.h"
#include "Components/DirectionalLightComponent.h"
#include "WayfarerWorldLayers.h"
#include "WayfarerWorldReference.h"
#include "Slate/SlateViewportProvider.h"
#include "RHIGPUReadback.h"
#include "RHICommandList.h"
#include "RenderingThread.h"
#include "Misc/App.h"
#include "Camera/CameraComponent.h"
#include "Misc/Guid.h"
#include "Misc/ScopeExit.h"
#include "Misc/CommandLine.h"
namespace FirstHaulObserver {
extern int32 Events[13];
constexpr int32 VFrames=9, AFrames=192;
constexpr uint32 PCM=65536, Pix=1920*1080*4, Start=1u<<20;
constexpr uint32 BaseVideo=Start+AFrames*PCM, Size=BaseVideo+VFrames*(Pix+64);
static FPlatformMemory::FSharedMemoryRegion* Area=nullptr;
static uint8* Buffer=nullptr;
static bool ShowFrames=false;
static FDelegateHandle Video;
static int32 VideoNumber=0,PressSeen=0,StatusSeq=0,FrameSeq=0;
static double LastStatus=0.,LastTick=0.;
static uint32& I32(uint32 Offset){return *reinterpret_cast<uint32*>(Buffer+Offset);}
static double& ClockAt(uint32 Offset){return *reinterpret_cast<double*>(Buffer+Offset);}
static void Publish(uint32 Offset,uint32 Value){
    FPlatformMisc::MemoryBarrier();
    *reinterpret_cast<volatile uint32*>(Buffer+Offset)=Value;
}
class Sound final : public ISubmixBufferListener {
    uint8* Data=nullptr;
    uint32 Id=0;
public:
    explicit Sound(uint8* DataIn):Data(DataIn){}
    virtual const FString& GetListenerName()const override{
        static const FString Name(TEXT("K01 isolate: master output only"));return Name;
    }
    virtual bool IsRenderingAudio()const override{return true;}
    virtual void OnNewSubmixBuffer(const USoundSubmix*,float* Samples,int32 N,int32 Channels,int32 Hz,double Seconds) override{
        if(!Samples||N<=0)return;
        const double At=FPlatformTime::Seconds();
        const int32 Batch=Channels>0 ? ((PCM-64)/(4*Channels))*Channels:0;
        if(Batch>0 && Hz>0){
            for(int32 J=0;J<N;J+=Batch){
                const int32 Count=FMath::Min(N-J,Batch);
                uint32 Seq=++Id;
                uint8* Block=Data+Start+(Seq%AFrames)*PCM;
                *reinterpret_cast<volatile uint32*>(Block)=0;
                FPlatformMisc::MemoryBarrier();
                *reinterpret_cast<uint32*>(Block+4)=Count;
                *reinterpret_cast<uint32*>(Block+8)=Channels;
                *reinterpret_cast<uint32*>(Block+12)=Hz;
                *reinterpret_cast<double*>(Block+16)=At+double(J)/(Hz*Channels);
                *reinterpret_cast<double*>(Block+24)=Seconds;
                FMemory::Memcpy(Block+64,Samples+J,Count*sizeof(float));
                FPlatformMisc::MemoryBarrier();
                *reinterpret_cast<volatile uint32*>(Block)=Seq;
                *reinterpret_cast<volatile uint32*>(Data+8)=Seq;
            }
        }
        // Suppress only this automated off-screen test process after tapping its own final mix.
        FMemory::Memzero(Samples,N*sizeof(float));
    }
};
static TSharedPtr<Sound,ESPMode::ThreadSafe> MainMix;
static void AttachAudio(){
    if(!MainMix && GEngine){
        if(auto* Device=GEngine->GetMainAudioDeviceRaw()){
            MainMix=MakeShared<Sound,ESPMode::ThreadSafe>(Buffer);
            Device->RegisterSubmixBufferListener(MainMix.ToSharedRef(), Device->GetMainSubmixObject());I32(60)=1;
        }
    }
}
// Tick of the HUD slate work panel which is drawn into this very backbuffer.
// A 10 Hz poll just before presentation can miss a transfer edge.
struct ManifestTick{
    uint32 Frame=0; int32 Stored=0; float Along=0; uint32 Flags=0; double Time=0.;
};
static ManifestTick CurrentLabels;
static_assert(sizeof(ManifestTick)<=40);
struct Slot {
    ManifestTick Labels;
    TUniquePtr<FRHIGPUTextureReadback> Read;
    int32 W=0,H=0,Layout=0;
    double Time=0;
};
static Slot Queue[5];
static int32 Head=0,Count=0;
static double Next=0.;
static void Presented(SWindow&,ISlateViewportProvider& Provider) {
    if(!Buffer)return;
    auto* Surface=Provider.GetBackBufferResource();
    if(!Surface)return;
    const int32 W=Surface->GetSizeX(),H=Surface->GetSizeY();
    const EPixelFormat F=Surface->GetFormat();
    const int32 Layout=F==PF_B8G8R8A8?1:(F==PF_A2B10G10R10?2:(F==PF_R8G8B8A8?3:0));
    I32(40)=W;I32(44)=H;I32(48)=F;I32(52)=Layout;
    if(!Layout||W>1920||H>1080||W<400||H<200)return;
    const double Now=FPlatformTime::Seconds();
    while(Count>0&&Queue[Head].Read->IsReady()){
        auto& R=Queue[Head];
        int32 Stride=0,Rows=0;
        const auto* Src=static_cast<const uint8*>(R.Read->Lock(Stride,&Rows));
        if(Src&&Stride>=R.W&&Rows>=R.H){
            const uint32 Seq=++VideoNumber;
            const uint32 Offset=BaseVideo+(Seq%VFrames)*(Pix+64);
            Publish(Offset,0);FPlatformMisc::MemoryBarrier();
            I32(Offset+4)=R.W;I32(Offset+8)=R.H;I32(Offset+12)=R.Layout;ClockAt(Offset+16)=R.Time;
            FMemory::Memcpy(Buffer+Offset+24,&R.Labels,sizeof(R.Labels));
            if(R.W==Stride)FMemory::Memcpy(Buffer+Offset+64,Src,4*R.H*R.W);
            else for(int32 J=0;J<R.H;J++)FMemory::Memcpy(Buffer+Offset+64+J*R.W*4,Src+J*Stride*4,R.W*4);
            Publish(Offset,Seq);Publish(4,Seq);
        }else ++I32(56);
        if(Src)R.Read->Unlock();
        Head=(Head+1)%5;--Count;
    }
    const int32 Desired=FMath::Clamp(int32(I32(36)),0,60);
    if(Desired<=0||Now<Next||Count==5)return;
    const double T=1.0/Desired;
    Next=FMath::Max(Next+T,Now+.24*T);
    auto& R=Queue[(Head+Count)%5];
    if(!R.Read)R.Read=MakeUnique<FRHIGPUTextureReadback>(FName(TEXT("K01Frame")));
    auto& Cmd=FRHICommandListExecutor::GetImmediateCommandList();
    R.Read->EnqueueCopy(Cmd,Surface);
    R.Labels=CurrentLabels;
    R.Time=Now;R.W=W;R.H=H;R.Layout=Layout;++Count;
}
static bool Active(){return Buffer!=nullptr;}
void Early(){
    if(Active()||!FParse::Param(FCommandLine::Get(),TEXT("RenderOffScreen"))||
       !FParse::Param(FCommandLine::Get(),TEXT("WayfarerDesktopProfile"))||
       FParse::Param(FCommandLine::Get(),TEXT("WayfarerPackageAudit")))return;
    FString Id;FGuid Guid;
    if(!FParse::Value(FCommandLine::Get(),TEXT("FirstHaulTest="),Id)||
       !FGuid::ParseExact(Id,EGuidFormats::DigitsWithHyphensInBraces,Guid))return;
    Area=FPlatformMemory::MapNamedSharedMemoryRegion(Id,false,FPlatformMemory::Read|FPlatformMemory::Write,Size);
    if(!Area)return;
    Buffer=static_cast<uint8*>(Area->GetAddress());
    if(I32(0)!=0x4B303146){Buffer=nullptr;return;}
    FApp::SetUnfocusedVolumeMultiplier(1.f);
    ClockAt(24)=FPlatformTime::Seconds();ShowFrames=I32(36)>0;
    AttachAudio();
    if(ShowFrames)Video=FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().AddStatic(&Presented);
    Publish(32,1);
}
void Close(){
    if(!Buffer)return;
    if(Video.IsValid()&&FSlateApplication::IsInitialized()){
        FSlateApplication::Get().GetRenderer()->OnBackBufferReadyToPresent().Remove(Video);
        Video.Reset();FlushRenderingCommands();
        for(auto& S:Queue)S.Read.Reset();
    }
    if(MainMix&&GEngine){
        if(auto* Device=GEngine->GetMainAudioDeviceRaw())Device->UnregisterSubmixBufferListener(MainMix.ToSharedRef(),Device->GetMainSubmixObject());
    }
    // The process holds the pages until the mixer and render threads have drained.
    Publish(32,2);
}
static void Frame(double Now,float Delta){
    auto Id=++FrameSeq;
    const uint32 At=524288+(Id%16384)*32;
    ClockAt(At)=Now;ClockAt(At+8)=LastTick>0.?Now-LastTick:0.;ClockAt(At+16)=Delta;
    LastTick=Now; Publish(At+24,Id);Publish(64,Id);
}
static void State(const WFData::Map& Report){
    const FString Raw=WFData::Json(Report);
    FTCHARToUTF8 Encoded(*Raw);
    if(Encoded.Length()>240000){I32(72)=Encoded.Length();return;}
    const int32 Id=++StatusSeq;const uint32 At=16384+(Id&1)*245760;
    I32(At)=Encoded.Length();FMemory::Memcpy(Buffer+At+4,Encoded.Get(),Encoded.Length());Publish(12,Id);
}
static WFData::Map Input(){
    const auto Id=static_cast<int32>(I32(16));if(Id==PressSeen)return nullptr;
    FPlatformMisc::MemoryBarrier();
    const uint32 N=I32(20);
    if(N>14400||!N)return nullptr;
    FUTF8ToTCHAR T(reinterpret_cast<ANSICHAR*>(Buffer+1024),N);
    PressSeen=Id;return WFData::Parse(FString(T.Length(),T.Get()));
}
}
