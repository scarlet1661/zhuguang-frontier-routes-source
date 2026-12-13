"""Timing-only probe. Names outside the telemetry injector mark it non-distributable."""
def instrument(read,write,patch):
    name='WayfarerSaveStore.cpp'
    c=patch(read(name),"using namespace WFData;",'''using namespace WFData;
namespace FirstHaulObserver {
    double Stage[12]={};
    void Stamp(int32 i){Stage[i]=FPlatformTime::Seconds();}
}''')
    for i,point in enumerate([
        'if(!Loaded||ReadOnly||!FWayfarerSession::Valid(State))',
        'for(int32 J=0;J<5;J++)',
        'HANDLE Gate=CreateFileW',
        'FString Text=Encode(State);',
        'FTCHARToUTF8 Bytes(*Text);HANDLE File=',
        'DWORD Count=0;',
        'FString Staged;if(!Read(Pending',
        'bool Exists=IFileManager',
        'const int OldVersion=',
        'bool Moved=Exists?',
        'if(!Moved)LastError=',
        'if(OldValid&&!MoveFileExW'
    ]):
        c=patch(c,point,'FirstHaulObserver::Stamp('+str(i)+');'+point)
    write(name,c)
    f='WayfarerGameRuntime.cpp'
    c=patch(read(f),'const bool Ok=Save->Persist(Payload);','''const bool Ok=Save->Persist(Payload);
        FirstHaulObserver::End=FPlatformTime::Seconds();''')
    write(f,'namespace FirstHaulObserver { double End=0; }\n'+c)
    h='WayfarerClientHUD.cpp'
    # The HUD packet itself is injected by the lab build.
    write(h,patch(read(h),'using namespace WFData;\nnamespace\n{',
        'namespace FirstHaulObserver {extern double Stage[12],End;}\nusing namespace WFData;\nnamespace\n{'))

def packet(hud,patch):
    key='    Map Packet=Make({'
    fields=['{"diskAt",FirstHaulObserver::Stage[0]},']
    for i in range(12):
        end='FirstHaulObserver::Stage[%d]'%(i+1) if i<11 else 'FirstHaulObserver::End'
        fields.append('{"disk%d",1000.*(%s-FirstHaulObserver::Stage[%d])},'%(i,end,i))
    return patch(hud,key,key+'\n        '+'\n        '.join(fields))
