#include "WayfarerGameRuntime.h"
#include "WayfarerCharacter.h"
#include "WayfarerView.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "UnrealClient.h"
#include "Misc/Paths.h"
#include "Misc/FileHelper.h"
#include "Misc/EngineVersion.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformApplicationMisc.h"
#include "HAL/PlatformFileManager.h"
#include "HAL/PlatformFile.h"
#include "HAL/PlatformProcess.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "ImageUtils.h"
#include "ImageCore.h"
#include "WayfarerCatalog.h"

namespace WFField413 {
using namespace WFData;
// No command parameters, text input, session serials, identities or file paths.
struct FTrail {
    TWeakObjectPtr<AWayfarerGameRuntime> Owner;
    TArray<FString> Ops;
};
static FTrail& Recent(AWayfarerGameRuntime* Actor) {
    static FTrail Trail;
    if(Trail.Owner.Get()!=Actor){ Trail.Owner=Actor;Trail.Ops.Reset(); }
    return Trail;
}
void Record(AWayfarerGameRuntime* Actor,const FString& Cmd){
    static const TCHAR* Names[]={TEXT("resume"),TEXT("pause"),TEXT("travel"),TEXT("stop"),TEXT("external"),
        TEXT("seat"),TEXT("leave"),TEXT("use"),TEXT("interact"),TEXT("log"),TEXT("flashlight"),TEXT("close"),
        TEXT("crew"),TEXT("inventory"),TEXT("map"),TEXT("guide"),TEXT("workbench"),TEXT("loading"),TEXT("cargo"),TEXT("services")};
    for(const auto* Name:Names)if(Cmd.Equals(Name,ESearchCase::CaseSensitive)){
        auto& Ops=Recent(Actor).Ops;
        if(Ops.Num()==6)Ops.RemoveAt(0);
        Ops.Emplace(Name);
        return;
    }
}
static List Trail(AWayfarerGameRuntime* Actor){
    List L;
    for(const auto& Label:Recent(Actor).Ops)L.Add(V(Label).Data);
    return L;
}
static FString ReadVersion(){
    // The Windows installer keeps a tiny, numeric marker beside its launcher.
    // Do not infer a version from the user's path or the mutable "current" pointer.
    FString Path=FPaths::ConvertRelativePathToFull(FString(FPlatformProcess::BaseDir())/TEXT("../../../Zhuguang.version"));
    auto& Disk=FPlatformFileManager::Get().GetPlatformPhysical();
    if(!Disk.FileExists(*Path))return {};
    TUniquePtr<IFileHandle> File(Disk.OpenRead(*Path));
    if(!File)return {};
    const int64 N=File->Size();
    uint8 Buf[20]={};
    if(N<5||N>20||!File->Read(Buf,N))return {};
    FString Out;
    int32 Dots=0,Digits=0,Part=0;
    for(int32 I=0;I<N;++I){
        const uint8 Ch=Buf[I];
        if(Ch==10&&I==N-1)break;
        if(Ch==13&&I==N-2&&Buf[I+1]==10)break;
        if(Ch==46){
            if(++Dots>2||!Digits)return {};
            Digits=Part=0;
        }else{
            if(Ch<48||Ch>57||(!Part&&Digits)||++Digits>5)return {};
            Part=10*Part+int32(Ch)-48;
            if(Part>65534)return {};
        }
        Out.AppendChar(static_cast<TCHAR>(Ch));
    }
    return Dots==2&&Digits?Out:FString();
}
static const FString& Release(){static const FString Value=ReadVersion();return Value;}
static FString Build(){return TEXT("crossing@BUILD@");}
static bool Shared(){return FParse::Param(FCommandLine::Get(),TEXT("WayfarerSharedLane"));}
FString Badge(){
    return (Release().IsEmpty()?FString(TEXT("本地")):FString(TEXT("v"))+Release())+
        TEXT("  /  ")+Build()+ (Shared()?TEXT("  /  联机"):TEXT("  /  单人"));
}
static FString Engine(){
    const auto& V0=FEngineVersion::Current();
    return FString::Printf(TEXT("%u.%u.%u"),unsigned(V0.GetMajor()),unsigned(V0.GetMinor()),unsigned(V0.GetPatch()));
}
static FString Port(const FString& Id){
    for(const auto& Place:WFCatalog::Places())
        if(Id.Equals(Place.Id,ESearchCase::CaseSensitive))return Place.Id;
    return Id.IsEmpty()?FString():FString(TEXT("other"));
}
static FString Sector(const FString& Id){
    const FString K=Port(Id);
    return K.IsEmpty()||K==TEXT("other")?FString(TEXT("航行中")):WFView::Station(K);
}
static bool PrivateNote(const FString& In){
    // A local note may include arbitrary words. Never include the note in copy.
    for(const TCHAR* Token:{TEXT("\\"),TEXT("/Users/"),TEXT("/home/"),TEXT(":/"),TEXT("@"),TEXT("://"),
        TEXT("sk-"),TEXT("ghp_"),TEXT("github_"),TEXT("bearer "),TEXT("authorization"),TEXT("password"),
        TEXT("secret"),TEXT("token="),TEXT("api_key"),TEXT("apikey"),TEXT("PRIVATE KEY"),TEXT("密钥："),TEXT("密码：")})
        if(In.Contains(Token))return true;
    return false;
}
static bool Discard(const FString& Where,const FString& Id){
    if(Id.IsEmpty()||!Id.StartsWith(TEXT("BUG-"))||Where.IsEmpty()||FPaths::GetCleanFilename(Where)!=Id)return false;
    auto& Files=IFileManager::Get();
    bool Ok=true;
    for(auto* Name:{TEXT("screenshot.png"),TEXT("report.json"),TEXT("report.json.pending"),TEXT("crop.pending")}){
        const FString Child=Where/Name;
        if(Files.FileExists(*Child)&&!Files.Delete(*Child,true,false,true))Ok=false;
    }
    return Ok&&Files.DeleteDirectory(*Where,false,false);
}

static FString CancelPending;
static FString Target;
static FIntRect Selection(0,0,0,0);
static bool TextOnly=false;
static FString LastSaved;
void Select(const FString& Id,FIntRect Area,bool Omit){
    Target=Id;Selection=Area;TextOnly=Omit;
}
// No full-size second copy in the final folder. Decode the game capture only,
// use image pixels (not screen units), and replace it before marking success.
static bool SavePicture(const FString& Folder,const FString& Id,const Map& Record){
    if(!B(Record,"screenshotAvailable")||Target!=Id||(LastSaved==Id&&!TextOnly))return true;
    auto& Files=IFileManager::Get();
    const auto Shot=Folder/TEXT("screenshot.png");
    if(TextOnly){
        if(Files.FileExists(*Shot)&&!Files.Delete(*Shot,true,false,true))return false;
        Set(Record,"screenshotAvailable",false);LastSaved=Id;return true;
    }
    const auto R=Selection;
    if(!R.Width()&&!R.Height())return Files.FileSize(*Shot)>0;
    FImage Frame;
    if(!FImageUtils::LoadImage(*Shot,Frame)||Frame.Format!=ERawImageFormat::BGRA8||Frame.NumSlices!=1||
        R.Min.X<0||R.Min.Y<0||R.Width()<1||R.Height()<1||R.Max.X>Frame.SizeX||R.Max.Y>Frame.SizeY)return false;
    TArray64<FColor> Out;
    Out.SetNumUninitialized(int64(R.Width())*R.Height());
    for(int32 Y=0;Y<R.Height();++Y)FMemory::Memcpy(Out.GetData()+int64(Y)*R.Width(),
        Frame.AsBGRA8().GetData()+int64(Y+R.Min.Y)*Frame.SizeX+R.Min.X,int64(R.Width())*sizeof(FColor));
    TArray64<uint8> Png;
    const FString Temp=Folder/TEXT("crop.pending");
    if(!FImageUtils::CompressImage(Png,TEXT("png"),FImageView(Out.GetData(),R.Width(),R.Height()))||
       !FFileHelper::SaveArrayToFile(Png,*Temp)||!Files.Move(*Shot,*Temp,true,false,false,true))return false;
    Set(Record,"cropPx",Array({R.Min.X,R.Min.Y,R.Width(),R.Height()}));LastSaved=Id;return true;
}
}
using namespace WFData;
namespace
{
List Vector(FVector P){return Array({P.X,P.Y,P.Z});}
bool Write(const FString& Directory,const Map& Data){auto Path=Directory/TEXT("report.json");auto Temp=Directory/TEXT("report.json.pending");if(!FFileHelper::SaveStringToFile(Json(Data),*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM))return false;return IFileManager::Get().Move(*Path,*Temp,true,true,false,true);}
}
void AWayfarerGameRuntime::OpenBugReport()
{
    if(!Game||Game->ReportOpen||!Player)return;if(ReportCapturePending){ReportError=TEXT("上一张截图仍在保存，请稍候。");return;}ReportDirectory.Empty();ReportId.Empty();ReportError.Empty();ReportSaved=false;
    FString Root;
    if(!FixtureDirectory.IsEmpty()){
        auto Full=FPaths::ConvertRelativePathToFull(FixtureDirectory);auto Allowed=FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()/TEXT("Automation/Verification"))+TEXT("/");FPaths::NormalizeFilename(Full);FPaths::NormalizeFilename(Allowed);if(!Full.StartsWith(Allowed)||!FPaths::GetCleanFilename(Full).StartsWith(TEXT("save_"))){ReportError=TEXT("测试报告路径被拒绝。");return;}Root=Full/TEXT("BugReports");
    }else{
        if(IsRunningCommandlet()){ReportError=TEXT("后台验证必须使用独立报告目录。");return;}
#if WITH_EDITOR
        Root=FPaths::ProjectDir()/TEXT("BugReports");
#else
        Root=FPaths::ProjectSavedDir()/TEXT("BugReports");
#endif
    }
    ReportId=TEXT("BUG-")+FDateTime::Now().ToString(TEXT("%Y%m%d-%H%M%S-"))+FGuid::NewGuid().ToString(EGuidFormats::Digits).Left(8).ToLower();ReportDirectory=FPaths::ConvertRelativePathToFull(Root/ReportId);if(IFileManager::Get().DirectoryExists(*ReportDirectory)||!IFileManager::Get().MakeDirectory(*ReportDirectory,true)){ReportError=TEXT("无法创建本机报告目录。");ReportDirectory.Empty();return;}
    auto Camera=Player->Camera;auto Start=Camera->GetComponentLocation(),Direction=Camera->GetForwardVector();auto End=Start+Direction*10000;auto Rot=Camera->GetComponentRotation();FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(WayfarerReport),false,Player);bool Mark=GetWorld()->LineTraceSingleByChannel(Hit,Start,End,ECC_Visibility,Query);
    struct FCandidate{double Distance;Map Data;};TArray<FCandidate> Candidates;
    for(TActorIterator<AActor> It(GetWorld());It;++It){
        if(It->IsHidden())continue;
        TArray<UStaticMeshComponent*> Meshes;It->GetComponents(Meshes);
        for(auto C:Meshes){
            if(!C->IsVisible()||C->bHiddenInGame||!C->GetStaticMesh())continue;
            const auto Box=C->Bounds.GetBox();
            if(!FMath::LineBoxIntersection(Box,Start,End,End-Start))continue;
            // Hash the static mesh asset id; no actor names, tags or raw paths.
            const auto Key=FString::Printf(TEXT("%08X"),FCrc::StrCrc32(*C->GetStaticMesh()->GetPathName()));
            Candidates.Add({FVector::Distance(Start,Box.GetCenter()),Make({{"meshKey",Key},
                {"boundsMinCm",Vector(Box.Min)},{"boundsMaxCm",Vector(Box.Max)}})});
        }
    }
    Candidates.Sort([](const FCandidate& A,const FCandidate& B){return A.Distance<B.Distance;});List Parts;for(int J=0;J<FMath::Min(12,Candidates.Num());J++)Parts.Add(V(Candidates[J].Data).Data);
    const auto& Nav413=Game->Flight.State;
    auto State=Make({{"dock",WFField413::Port(Nav413.Dock)},{"destination",WFField413::Port(Game->Flight.Destination)},
        {"speed",Game->Flight.Speed},{"cruise",Game->Flight.Cruise},{"cargoBusy",Game->Cargo.Busy()},
        {"external",Player->External},{"seated",Player->Seated},{"panelOpen",!Game->Panel.IsEmpty()},
        {"title",!Game->Started},{"paused",Game->Paused},{"shipMetres",Array({Nav413.Position.X,Nav413.Position.Y,Nav413.Position.Z})}});
    ReportData=Make({{"schema",2},{"engine","unreal"},{"engineVersion",WFField413::Engine()},
        {"gameVersion",WFField413::Build()},{"releaseVersion",WFField413::Release()},
        {"channel",WFField413::Release().IsEmpty()?"local":"playtest"},
        {"mode",WFField413::Shared()?"shared":"solo"},{"recentActions",WFField413::Trail(this)},
        {"reportId",ReportId},{"createdLocal",FDateTime::Now().ToIso8601()},{"description",""},
        {"location",WFField413::Sector(Game->NearbyStation())},{"playerFeetUnityMetres",Array({Game->Feet.X,Game->Feet.Y,Game->Feet.Z})},
        {"camera",Make({{"positionCm",Vector(Start)},{"rotationDegrees",Array({Rot.Pitch,Rot.Yaw,Rot.Roll})},{"fov",Camera->FieldOfView}})},
        {"marker",Make({{"physicsHit",Mark},{"positionCm",Vector(Mark?Hit.ImpactPoint:End)}})},{"candidates",Parts},
        {"candidateNotice","Bounds only, ordered nearest first."},{"runtime",State},{"containsSaveOrAccount",false},
        {"uploaded",false},{"screenshotAvailable",false},{"headless",IsRunningCommandlet()}});
    if(!Write(ReportDirectory,ReportData)){ReportError=TEXT("本机报告写入失败，尚未完成提交。");return;}Game->ApproachHistory.Reset();Game->ReportOpen=true;Game->Flight.SuspendManual();ReportCapturePending=!IsRunningCommandlet();ReportCaptureDeadline=FPlatformTime::Seconds()+5;if(ReportCapturePending)FScreenshotRequest::RequestScreenshot(ReportDirectory/TEXT("screenshot.png"),true,false);RefreshInput();
}
void AWayfarerGameRuntime::PollBugScreenshot(){
    if(!ReportCapturePending||!ReportData)return;
    bool Exists=IFileManager::Get().FileSize(*(ReportDirectory/TEXT("screenshot.png")))>0;
    if(!Exists&&FPlatformTime::Seconds()<=ReportCaptureDeadline)return;
    ReportCapturePending=false;
    if(WFField413::CancelPending==ReportId){
        if(!WFField413::Discard(ReportDirectory,ReportId))Game->Message=TEXT("未能清除本地草稿");
        WFField413::CancelPending.Empty();return;
    }
    Set(ReportData,"screenshotAvailable",Exists);
    if(!Write(ReportDirectory,ReportData))ReportError=TEXT("截图状态写入失败。");
    else if(!Exists)ReportError=TEXT("未取得画面，仍可保存文字。");
}
bool AWayfarerGameRuntime::SubmitBugReport(const FString& Description){
    if(!Game||!Game->ReportOpen||!ReportData||ReportCapturePending||ReportSaved)return false;
    if(Description.TrimStartAndEnd().IsEmpty()){ReportError=TEXT("请简要描述遇到的问题。");return false;}
    if(Description.Len()>4000){ReportError=TEXT("描述限 4000 字");return false;}
    if(WFField413::PrivateNote(Description)){ReportError=TEXT("请删去路径、联系方式或密钥");return false;}
    if(!WFField413::SavePicture(ReportDirectory,ReportId,ReportData)){
        ReportError=TEXT("图片未保存，请检查磁盘或改用纯文字");return false;
    }
    Set(ReportData,"description",Description.TrimStartAndEnd());
    ReportSaved=Write(ReportDirectory,ReportData);
    if(!ReportSaved)ReportError=TEXT("报告保存失败，请重试。");else ReportError.Empty();
    return ReportSaved;
}
void AWayfarerGameRuntime::CloseBugReport(){
    if(Game&&Game->ReportOpen&&!ReportSaved&&!ReportDirectory.IsEmpty()){
        if(ReportCapturePending)WFField413::CancelPending=ReportId;
        else if(!WFField413::Discard(ReportDirectory,ReportId))Game->Message=TEXT("未能清除本地草稿");
    }
    if(Game)Game->ReportOpen=false;
    RefreshInput();
}
void AWayfarerGameRuntime::CopyBugReport(){
    if(!ReportSaved||IsRunningCommandlet()||!ReportData)return;
    const auto Cam=M(ReportData,"camera");
    // Only bounded controls; no directory, player text, profile or screenshot.
    const auto Summary=WFField413::Badge()+TEXT("\n")+ReportId+TEXT("  ")+S(ReportData,"location")+
        TEXT("\n")+Json(Make({{"view",Cam},{"inputs",A(ReportData,"recentActions")}}));
    FPlatformApplicationMisc::ClipboardCopy(*Summary);
}
