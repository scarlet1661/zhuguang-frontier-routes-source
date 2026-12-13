// Write only the uncommitted bytes for an ordinary steady-flight checkpoint.
// No worker ever owns a campaign, a controller, a UObject or the live filename.
struct FWayfarerRouteBytes
{
    enum class EWrite : uint8 { NotCreated, Incomplete, Flushed };
    FString Filename,Encoded;
    TFuture<EWrite> Task;

    FWayfarerRouteBytes(const FString& Target, FString Text)
        :Filename(Target+TEXT(".pending-")+FGuid::NewGuid().ToString(EGuidFormats::Digits)),Encoded(MoveTemp(Text))
    {
        FTCHARToUTF8 UTF8(*Encoded);
        TArray<uint8> Bytes;
        Bytes.Append(reinterpret_cast<const uint8*>(UTF8.Get()),UTF8.Length());
        Task=Async(EAsyncExecution::ThreadPool,[Path=Filename,Data=MoveTemp(Bytes)](){
#if PLATFORM_WINDOWS
            HANDLE File=CreateFileW(*Path,GENERIC_WRITE,0,nullptr,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr);
            if(File==INVALID_HANDLE_VALUE)return EWrite::NotCreated;
            DWORD Count=0;
            const bool Ok=WriteFile(File,Data.GetData(),Data.Num(),&Count,nullptr)
                && Count==DWORD(Data.Num()) && FlushFileBuffers(File);
            const bool Closed=!!CloseHandle(File);
            return Ok&&Closed?EWrite::Flushed:EWrite::Incomplete;
#else
            return EWrite::NotCreated;
#endif
        });
    }
    // Only the game thread claims a completed, byte-identical file. The normal
    // save gate, generation check, readback, backup and atomic swap still apply.
    bool Claim(const FString& Text,FString& Out)
    {
        if(!Encoded.Equals(Text,ESearchCase::CaseSensitive))return false;
        Task.Wait();
        if(Task.Get()!=EWrite::Flushed)return false;
        Out=MoveTemp(Filename);
        return true;
    }
    ~FWayfarerRouteBytes()
    {
        if(!Filename.IsEmpty()&&Task.IsValid()){
            Task.Wait();
            if(Task.Get()!=EWrite::NotCreated)IFileManager::Get().Delete(*Filename,false,true,true);
        }
    }
};

bool FWayfarerSaveStore::StageRoute(const Map& Payload)
{
#if PLATFORM_WINDOWS
    if(!Loaded||ReadOnly||!FWayfarerSession::Valid(Payload))return false;
    RouteBytes=MakeShared<FWayfarerRouteBytes>(FilePath,Encode(Payload));
    return true;
#else
    return false;
#endif
}
bool FWayfarerSaveStore::RouteReady() const
{
    return RouteBytes.IsValid()&&RouteBytes->Task.IsReady();
}
