"""Rebuild the original World271 collision pack with its editor commandlet, out of tree."""
from station_cook import (HERE, LAB, OUT, ART, PACKAGE, baseline, digest, store, load, packed,
                          acceptance_session, reserve)
import ctypes, tempfile, subprocess, shutil, time
from pathlib import Path
DEST=OUT/'contact'
REFERENCE=OUT.with_name('Stations271-20261031')/'runtime-20261031-193351-8210f86a/runtime-manifest.json'
SIGNATURE='715dcf563ef69e44b956dfd0877f7ea9814436510c70d1a5d75eae3e5e45c7e9'

def sources(host):
    p=host.host
    (p/'Automation/Evidence').mkdir(parents=True,exist_ok=True)
    plan=load(ART/'data/assembly.json')
    plan['collisions']={port:load(ART/f'data/collision_{port}.json')['proposals'] for port in ['meadow','relay']}
    store(p/'SourceData/p1.json',plan)
    proj=load(host.project)
    proj['Modules']=[dict(Name='K01Native',Type='Editor',LoadingPhase='Default')]
    store(host.project,proj)
    ini=p/'Config/DefaultGame.ini'
    ini.write_text(ini.read_text().replace('/Game/K01HelmNative','/Game/World271/Contacts'),encoding='utf8')
    src=p/'Source/K01Native'
    src.mkdir(parents=True,exist_ok=True)
    for q in [LAB/'Tools/World271/Native271.inc',LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Public/WayfarerData.h']:
        shutil.copyfile(q,src/q.name)
    (src.parent/'K01NativeEditor.Target.cs').write_text('''using UnrealBuildTool;
public class K01NativeEditorTarget : TargetRules {
    public K01NativeEditorTarget(TargetInfo Target):base(Target) {
        Type=TargetType.Editor;
        DefaultBuildSettings=BuildSettingsVersion.Latest;
        IncludeOrderVersion=EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("K01Native");
    }
}''',encoding='utf-8')
    (src/'K01Native.Build.cs').write_text('''using UnrealBuildTool;
public class K01Native : ModuleRules {
    public K01Native(ReadOnlyTargetRules Target):base(Target) {
        PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","UnrealEd","Json","PhysicsCore","Chaos"});
    }
}''',encoding='utf-8')
    (src/'HarbourCollisionsCommandlet.h').write_text('''#pragma once
#include "CoreMinimal.h"
#include "Commandlets/Commandlet.h"
#include "HarbourCollisionsCommandlet.generated.h"
UCLASS()
class UHarbourCollisionsCommandlet : public UCommandlet {
    GENERATED_BODY()
public:
    UHarbourCollisionsCommandlet();
    int32 Main(const FString& Params) override;
};
''',encoding='utf-8')
    (src/'HarbourCollisionsCommandlet.cpp').write_text('''#include "HarbourCollisionsCommandlet.h"
#include "UObject/SavePackage.h"
#include "Misc/PackageName.h"
#include "WayfarerData.h"
#include "Native271.inc"
IMPLEMENT_MODULE(FDefaultModuleImpl,K01Native)
UHarbourCollisionsCommandlet::UHarbourCollisionsCommandlet() {
    IsClient=false;IsServer=false;IsEditor=true;LogToConsole=true;ShowErrorCount=true;
}
int32 UHarbourCollisionsCommandlet::Main(const FString& Params){
    FString Input;
    if(!FFileHelper::LoadFileToString(Input,*(FPaths::ProjectDir()/TEXT("SourceData/p1.json"))))return 6;
    auto Plan=WFData::Parse(Input);
    if(!Plan||WFData::A(Plan,"units").Num()!=38)return 7;
    return Prepare271(Plan);
}
''',encoding='utf-8')

def module(host):
    sources(host)
    p=host.host
    binaries=host.engine.parents[1]
    command=[binaries/'ThirdParty/DotNet/10.0/win-x64/dotnet.exe',binaries/'DotNET/UnrealBuildTool/UnrealBuildTool.dll',
            'K01NativeEditor','Win64','Development','-Project='+str(host.project),'-WaitMutex','-NoHotReload','-NoUBA',
            '-NoXGE','-NoUBTMakefiles','-MaxParallelActions=5','-log='+str(p.parent/'logs/compile.log')]
    with reserve('build'),(p.parent/'logs/native-build.log').open('wb') as f:
        print('Building isolated contacts commandlet',flush=True)
        result=subprocess.run(command,cwd=p,stdout=f,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.returncode:raise RuntimeError('contact module build',result.returncode)

def invoke(tmp):
    assert digest(REFERENCE)==SIGNATURE
    assert digest(ART/'SHA256SUMS.txt')==PACKAGE
    frozen=load(OUT.with_name('World269-20261031')/'package-before.json')
    for name in ('assembly','collision_meadow','collision_relay'):
        key='data/'+name+'.json'
        assert digest(ART/key)==frozen[key]
    baseline.OUT=tmp
    host=baseline.private_host()
    module(host)
    with reserve('cook',timeout=180):
        host.run('build-contacts',[host.engine,host.project,'-run=HarbourCollisions','-NoShaderCompile',*host.flags])
        authors=host.host/'SourceData/world271-runtime.json'
        if load(REFERENCE)!=load(authors):raise RuntimeError('location or actor name differs from the validated rig')
        assert load(host.host/'Automation/Evidence/world271-prepare.json')['passed']
        host.run('cook-contacts',[host.engine,host.project,'-run=cook','-targetplatform=Windows','-NoZenStore','-unversioned',*host.flags])
        data=host.host/'Saved/Cooked/Windows/K01Native/Content/World271/Contacts'
        files=sorted(f for f in data.rglob('*') if f.is_file())
        meshes={f.stem for f in files if f.suffix=='.uasset'}
        assert len(meshes)==232 and meshes=={p['id'] for p in load(REFERENCE)['pieces'] if p['contact']}
        done=packed(host,tmp,files,'pakchunk990-Windows',DEST)
        store(DEST/'receipt.json',dict(package=PACKAGE,files=done,placement=SIGNATURE,components=len(meshes),
              nativeCommand=digest(LAB/'Tools/World271/Native271.inc')))
        print(len(meshes),done,flush=True)

def main():
    if ctypes.windll.shell32.IsUserAnAdmin():raise RuntimeError('ordinary token only')
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    if (DEST/'receipt.json').is_file():
        assert all(digest(DEST/k)==v for k,v in load(DEST/'receipt.json')['files'].items())
        assert digest(REFERENCE)==SIGNATURE
        print('reusing sealed contact pack');return
    assert shutil.disk_usage(OUT).free>20*1024**3
    DEST.mkdir(exist_ok=True,parents=True)
    with acceptance_session(),tempfile.TemporaryDirectory(prefix='ZGC1-',ignore_cleanup_errors=True) as d:
        tmp=Path(d).resolve()
        try:invoke(tmp)
        except BaseException:
            issues=[]
            for p in (tmp/'logs').glob('*.log'):
                lines=p.read_text('utf8',errors='replace').splitlines()
                problems=[line[:350] for line in lines if 'error' in line.lower() or 'exception' in line.lower()]
                issues.extend([p.name]+(problems[:12] if problems else lines[-5:]))
            (DEST/'issue.txt').write_text('\n'.join(issues)[:17300],'utf8')
            raise
        finally:
            for dt in (.3,.6,1.,2.,4.):
                try:
                    for f in (tmp/'logs').glob('*.log'):f.unlink(missing_ok=True)
                    break
                except PermissionError:time.sleep(dt)
if __name__=='__main__':main()
