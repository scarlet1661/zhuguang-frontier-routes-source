#include "WayfarerWorld261AuditCommandlet.h"
#include "WayfarerWorldLayers.h"
#include "AssetToolsModule.h"
#include "IAssetTools.h"
#include "AssetImportTask.h"
#include "Factories/TextureFactory.h"
#include "Engine/Texture2D.h"
#include "TextureCompiler.h"
#include "UObject/SavePackage.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Misc/SecureHash.h"
#include "Serialization/JsonSerializer.h"
#include "Modules/ModuleManager.h"
#include "Interfaces/ITargetPlatformManagerModule.h"

UWayfarerWorld261AuditCommandlet::UWayfarerWorld261AuditCommandlet(){IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;}
int32 UWayfarerWorld261AuditCommandlet::Main(const FString& Params)
{
    if(FPlatformMisc::GetEnvironmentVariable(TEXT("WAYFARER_WORLD261_FIXED"))!=TEXT("MAIN261")||!FParse::Param(FCommandLine::Get(),TEXT("nullrhi")))return 2;
    const FString Root=FPaths::ProjectDir();
    if(!FPaths::FileExists(Root/TEXT("world261-marker.json")))return 2;
    const bool Reload=FParse::Param(*Params,TEXT("ReloadWorld261"));
    FString Text;TSharedPtr<FJsonObject> Plan;
    if(!FFileHelper::LoadFileToString(Text,*(Root/TEXT("SourceData/world261-plan.json")))||!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Plan))return 2;
    auto Report=MakeShared<FJsonObject>();TArray<TSharedPtr<FJsonValue>> Checks,Rows;bool Passed=true;
    auto Check=[&](FString Name,bool OK,FString Detail=TEXT("")){auto C=MakeShared<FJsonObject>();C->SetStringField(TEXT("name"),Name);C->SetBoolField(TEXT("passed"),OK);C->SetStringField(TEXT("detail"),Detail);Checks.Add(MakeShared<FJsonValueObject>(C));Passed&=OK;};
    const FString AssetRoot=Plan->GetStringField(TEXT("assetRoot"));
    if(!AssetRoot.StartsWith(TEXT("/Game/World261/R"))||AssetRoot.Contains(TEXT("..")))return 2;
    const auto Manager=ITargetPlatformManagerModule::Get();
    const auto Target=Manager?Manager->FindTargetPlatform(TEXT("Windows")):nullptr;
    Check(TEXT("explicit Windows CPU build target"),Target!=nullptr);
    for(const auto& V:Plan->GetArrayField(TEXT("textures")))
    {
        const auto S=V->AsObject();const auto Name=S->GetStringField(TEXT("name"));const FString Package=AssetRoot+TEXT("/")+Name,Path=Package+TEXT(".")+Name;
        if(!Reload){
            if(FPackageName::DoesPackageExist(Package))return 2;
            Check(Name+TEXT(" absent before import"),true);
            UAssetImportTask* Task=NewObject<UAssetImportTask>();Task->Filename=Root/TEXT("SourceData/World261")/(Name+TEXT(".png"));Task->DestinationPath=AssetRoot;Task->DestinationName=Name;Task->bAutomated=true;Task->bSave=false;Task->bReplaceExisting=false;Task->Factory=NewObject<UTextureFactory>();
            FModuleManager::LoadModuleChecked<FAssetToolsModule>(TEXT("AssetTools")).Get().ImportAssetTasks({Task});
        }
        auto T=LoadObject<UTexture2D>(nullptr,*Path);Check(Name+TEXT(" loaded"),T!=nullptr);if(!T)continue;
        const bool Scalar=S->GetBoolField(TEXT("scalar")),Exact=S->GetBoolField(TEXT("exact")),Mask=S->GetBoolField(TEXT("ownership")),SRGB=S->GetBoolField(TEXT("srgb")),Wrap=S->GetBoolField(TEXT("wrapU"));
        auto Compression=Scalar?TC_Grayscale:TC_Default;auto Mips=Exact?TMGS_NoMipmaps:TMGS_FromTextureGroup;
        if(!Reload){
            T->SRGB=SRGB;T->CompressionSettings=Compression;T->MipGenSettings=Mips;T->AddressX=Wrap?TA_Wrap:TA_Clamp;T->AddressY=TA_Clamp;T->Filter=Mask?TF_Nearest:TF_Bilinear;T->NeverStream=Exact;T->VirtualTextureStreaming=false;T->PostEditChange();
            FTextureCompilingManager::Get().FinishAllCompilation();
            FSavePackageArgs Args;Args.TopLevelFlags=RF_Public|RF_Standalone;Args.SaveFlags=SAVE_NoError;
            Check(Name+TEXT(" saved candidate"),UPackage::SavePackage(T->GetOutermost(),T,*FPackageName::LongPackageNameToFilename(Package,FPackageName::GetAssetPackageExtension()),Args));
        }
        FTextureCompilingManager::Get().FinishAllCompilation();
        Check(Name+TEXT(" dimensions"),T->Source.GetSizeX()==S->GetIntegerField(TEXT("width"))&&T->Source.GetSizeY()==S->GetIntegerField(TEXT("height")));
        const auto SourceFormat=S->GetIntegerField(TEXT("bits"))==16?TSF_G16:Scalar?TSF_G8:TSF_BGRA8;
        Check(Name+TEXT(" source bit depth and channels"),T->Source.GetFormat()==SourceFormat,FString::FromInt(T->Source.GetFormat()));
        TArray64<uint8> Bytes;const bool Decoded=T->Source.GetMipData(Bytes,0);
        const FString Digest=Decoded?FMD5::HashBytes(Bytes.GetData(),int32(Bytes.Num())):TEXT("");
        Check(Name+TEXT(" exact decoded source pixels"),Decoded&&Digest==S->GetStringField(TEXT("sourceMd5")),Digest);
        Check(Name+TEXT(" colour sampling and compression"),T->SRGB==SRGB&&T->CompressionSettings==Compression&&T->MipGenSettings==Mips&&T->AddressX==(Wrap?TA_Wrap:TA_Clamp)&&T->AddressY==TA_Clamp&&T->Filter==(Mask?TF_Nearest:TF_Bilinear)&&T->NeverStream==Exact&&!T->VirtualTextureStreaming);
        FString Platform=TEXT("not_required");
        if(Exact){
            // NullRHI intentionally has no running-platform texture resource.
            // Build Windows cooked data on CPU, without enabling rendering.
            Platform=TEXT("missing");
            bool Complete=false;
            if(Target){
                T->BeginCacheForCookedPlatformData(Target);
                const double Deadline=FPlatformTime::Seconds()+90.;
                while(!(Complete=T->IsCachedCookedPlatformDataLoaded(Target))&&FPlatformTime::Seconds()<Deadline)FPlatformProcess::Sleep(0.01f);
            }
            auto Data=T->GetCookedPlatformData();const auto Expected=SourceFormat==TSF_G16?PF_G16:PF_G8;
            Check(Name+TEXT(" Windows CPU cook completed"),Complete&&Data&&Data->Num()>0);
            if(Complete&&Data)for(auto& Pair:*Data){
                auto D=Pair.Value;const bool Has=D&&D->Mips.Num()==1;
                Check(Name+TEXT(" CPU-built platform precision"),Has&&D->PixelFormat==Expected,D?FString::FromInt(D->PixelFormat):TEXT("missing"));
                if(Has){auto& Bulk=D->Mips[0].BulkData;auto Raw=static_cast<const uint8*>(Bulk.LockReadOnly());const auto N=Bulk.GetBulkDataSize();Platform=Raw?FMD5::HashBytes(Raw,int32(N)):TEXT("");Bulk.Unlock();Check(Name+TEXT(" platform bytes retain scalar data"),Platform==S->GetStringField(TEXT("sourceMd5")),Platform);}
            }
        }
        auto Row=MakeShared<FJsonObject>();Row->SetStringField(TEXT("asset"),Path);Row->SetStringField(TEXT("sourceMd5"),Digest);Row->SetStringField(TEXT("platformMd5"),Platform);Rows.Add(MakeShared<FJsonValueObject>(Row));
    }
    using namespace WFWorldLayers;
    FSurfaceInput I;I.RequestedKey=TEXT("agri_surface:34114ce6:g1");I.Resources.ResourceKey=I.RequestedKey;I.Enabled=true;
    Check(TEXT("no initial resources never creates a hole"),PlanSurface(I).Mode==ESurface::Disabled&&!PlanSurface(I).UseOwnershipMask);
    I.Resources.FarHeight=I.Resources.RegionalColour=true;
    Check(TEXT("far fill ready without local"),PlanSurface(I).Mode==ESurface::FarFill);
    I.WantsLocal=true;I.Resources.NearHeight=I.Resources.Ownership=I.Resources.DepthCoverage=true;
    for(int32 Count=0;Count<36;++Count){I.Resources.ReadyChunks=Count;auto P=PlanSurface(I);Check(FString::Printf(TEXT("partial %d/36 keeps far fill without hole"),Count),P.Mode==ESurface::FarFill&&!P.UseOwnershipMask&&!P.DrawLocalTerrain);}
    I.Resources.ReadyChunks=36;auto P=PlanSurface(I);Check(TEXT("complete depth footprint switches atomically"),P.Mode==ESurface::LocalTerrain&&P.UseOwnershipMask&&P.DrawLocalTerrain&&P.MayReleasePrevious);
    I.Resources.DepthCoverage=false;Check(TEXT("assets loaded but render coverage missing stays far"),PlanSurface(I).Mode==ESurface::FarFill);I.Resources.DepthCoverage=true;
    I.HasVisibleFrame=true;I.VisibleKey=I.RequestedKey;I.Frozen=true;P=PlanSurface(I);Check(TEXT("pause save failure retains visible generation"),P.Mode==ESurface::KeepPrevious&&!P.MayReleasePrevious);I.Frozen=false;
    I.Resources.ResourceKey=TEXT("old_generation");Check(TEXT("late old-port completion cannot replace current frame"),PlanSurface(I).Mode==ESurface::KeepPrevious);
    I.VisibleKey=TEXT("different_port");Check(TEXT("cannot retain wrong-location frame"),PlanSurface(I).Mode==ESurface::Disabled);I.VisibleKey=I.RequestedKey;I.Resources.ResourceKey=I.RequestedKey;
    I.WantsLocal=false;I.Resources.FarHeight=false;P=PlanSurface(I);Check(TEXT("unload defers releasing local until replacement ready"),P.Mode==ESurface::KeepPrevious&&!P.MayReleasePrevious);
    I.Resources.FarHeight=true;P=PlanSurface(I);Check(TEXT("ready fallback removes mask before local unload"),P.Mode==ESurface::FarFill&&!P.UseOwnershipMask&&P.MayReleasePrevious);
    I.Enabled=false;Check(TEXT("candidate disabled does not override ordinary world"),PlanSurface(I).Mode==ESurface::Disabled);
    auto Vector=[](const TArray<TSharedPtr<FJsonValue>>& A){return FVector3d(A[0]->AsNumber(),A[1]->AsNumber(),A[2]->AsNumber());};
    const auto Star=Vector(Plan->GetArrayField(TEXT("star")));int Ports=0;
    for(const auto& Value:Plan->GetArrayField(TEXT("sunPorts"))){
        auto S=Value->AsObject();auto Port=WFStellar::Find(S->GetStringField(TEXT("id")));Check(TEXT("actual location exists"),Port!=nullptr);if(!Port)continue;++Ports;
        const auto Expected=Vector(S->GetArrayField(TEXT("toSunUE")));auto R=Sun(Star,Port->Frame.Origin,Port->Frame,FQuat4d::Identity);
        Check(Port->Id+TEXT(" native unrotated sun matches frozen table"),R.Valid&&(R.ToSunShip-Expected).Size()<1e-10);
        double Worst=0.;for(int Y=-180;Y<=180;Y+=30)for(int Pitch=-60;Pitch<=60;Pitch+=30){auto Q=FRotator3d(Pitch,Y,13).Quaternion();auto Rot=Sun(Star,Port->Frame.Origin,Port->Frame,Q);Worst=FMath::Max(Worst,(Q.RotateVector(Rot.ToSunShip)-Expected).Size());}
        Check(Port->Id+TEXT(" turning ship preserves physical sun direction"),Worst<1e-10,FString::SanitizeFloat(Worst));
    }
    Check(TEXT("all five location frames exercised"),Ports==5);
    const auto F=WFStellar::Locations()[0].Frame;Check(TEXT("degenerate sun rejected"),!Sun(Star,Star,F,FQuat4d::Identity).Valid);
    auto Bad=F;Bad.Right*=2;Check(TEXT("nonorthonormal frame rejected"),!Sun(Star,F.Origin,Bad,FQuat4d::Identity).Valid);
    Check(TEXT("invalid quaternion rejected"),!Sun(Star,F.Origin,F,FQuat4d(0,0,0,0)).Valid);
    Report->SetBoolField(TEXT("passed"),Passed);Report->SetBoolField(TEXT("gpuVerified"),false);Report->SetBoolField(TEXT("installed"),false);Report->SetStringField(TEXT("phase"),Reload?TEXT("reload"):TEXT("import"));Report->SetArrayField(TEXT("checks"),Checks);Report->SetArrayField(TEXT("textures"),Rows);
    FString Output;FJsonSerializer::Serialize(Report,TJsonWriterFactory<>::Create(&Output));
    const FString Out=Root/TEXT("Automation/Evidence")/(Reload?TEXT("world261-reload.json"):TEXT("world261-import.json"));
    FFileHelper::SaveStringToFile(Output,*Out);UE_LOG(LogTemp,Display,TEXT("WORLD261 passed=%d checks=%d"),Passed,Checks.Num());return Passed?0:1;
}
