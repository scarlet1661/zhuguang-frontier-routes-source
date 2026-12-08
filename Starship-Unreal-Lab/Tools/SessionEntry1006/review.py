"""Build the two-screen isolated client, retaining the complete VisorFocus1005 selection."""
import sys
import shutil
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import json

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(LAB/'Tools'))
from VisorDeparture1004 import review as visor
from SessionTitle1003 import review as r
EV=r.EV
BASE=EV/'VisorFocus1005'
OUT=EV/'SessionEntry1006'
PACKAGE=LAB/'Builds/Wayfarer-SessionEntry1006/Windows'
ENTRY=Path('WayfarerCandidate/Content/Slate/SessionEntry/entry.png')
PR='WayfarerRuntime/Private/'
SEED=visor.OLD/'shipping/helm-write/view-checkpoint.json'
FLAGS=['-WayfarerViewRead','-WayfarerViewSeat','-WayfarerViewSpace','-WayfarerVisorMovie','-WayfarerEntryMovie']
N=135


def prepare():
    r.prepare()
    r.OUT=visor.OUT=OUT
    r.DELTA=OUT/'runtime'
    r.BIN=OUT/'ordinary'
    visor.PACKAGE=PACKAGE
    shutil.copytree(BASE/'runtime',r.DELTA,dirs_exist_ok=True)
    shutil.copytree(BASE/'layers',OUT/'layers',dirs_exist_ok=True)
    pins=r.load(EV/'K01Release1000/production-selection.json')['sourcePaths']
    old_hashes=r.load(BASE/'ordinary/build.json')['sourceHashes']
    def edit(name, transform):
        src=BASE/'runtime'/name
        if not src.exists():src=LAB/pins[name] if name in pins else r.SRC/name
        assert r.digest(src)==old_hashes[name],name
        dest=r.DELTA/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(transform(src.read_text(encoding='utf-8-sig')),encoding='utf-8')
    rep=visor.replace_once
    shutil.copyfile(HERE/'WayfarerEntry.h',r.DELTA/PR/'WayfarerEntry.h')
    edit('WayfarerRuntime/WayfarerRuntime.Build.cs',lambda s:rep(s,'"RenderCore"','"HTTP","RenderCore"'))
    def module(s):
        s=rep(s,'WFEditorCompatibility::Install();','WFEditorCompatibility::Install(); WFEntry::Install();')
        s=rep(s,'WFEditorCompatibility::Remove();','WFEntry::Shutdown(); WFEditorCompatibility::Remove();')
        return (HERE/'entry.inc').read_text(encoding='utf-8')+'\n'+s
    edit(PR+'WayfarerRuntime.cpp',module)
    edit(PR+'WayfarerGameRuntime.cpp',lambda s:'#include "WayfarerEntry.h"\n'+rep(s,'    if(IsReady())return true;', '    if(IsReady())return true;\n    WFEntry::Show();'))
    def hud(s):
        s=rep(s,'AdvanceDeparture();if(TitlePendingFocus)', '''AdvanceDeparture();
        if(Runtime.IsValid())WFEntry::Advance(Runtime->GetWorld(),Runtime->Player&&Runtime->Player->Controller&&TitleSurface.IsValid(),Motion->Reduced);
        if(TitlePendingFocus&&!WFEntry::IsCovering())''')
        s=rep(s,'auto Message=Runtime?Runtime->StartupError:', 'WFEntry::Dismiss();auto Message=Runtime?Runtime->StartupError:')
        s=rep(s,'if(!InterfaceFont){UE_LOG','if(!InterfaceFont){WFEntry::Dismiss();UE_LOG')
        return '#include "WayfarerEntry.h"\n'+s
    edit(PR+'WayfarerClientHUD.cpp',hud)
    edit(PR+'WayfarerTitle316.inl',lambda s:rep(rep(s,'void SelectTitle(const FString& Id){',
        'void SelectTitle(const FString& Id){\n    if(WFEntry::IsCovering())return;'),
        'bool TitleKey(const FKeyEvent& E){','bool TitleKey(const FKeyEvent& E){\n    if(WFEntry::IsCovering())return true;'))
    def audit(s):
        marker='        if(Loading&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerVisorMovie"))){'
        s=rep(s,marker,'''        if(Loading&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerEntryProbe"))){
            if(WFEntry::GatewayState()==TEXT("connecting")||WFEntry::IsCovering()){
                if(Age<740)return;
            }
            PC->PlayerCameraManager->UpdateCamera(0);
            if(Step==0){
                Check(TEXT("gateway answered with the local campaign protocol"),WFEntry::GatewayState()==TEXT("ready"));
                Check(TEXT("gateway leaves local view available for takeover"),!G.Started&&Person->Seated&&!WFEntry::IsCovering()&&PC->PlayerCameraManager->GetCameraRotation().Equals(Look,.05));
                PresentationMetrics=Make({{"gateway",WFEntry::GatewayState()},{"saveMode","local"},{"seated",Person->Seated}});
                Check(TEXT("local save still enters play"),HUD->ClickAuditButton(TEXT("title:resume"))&&G.Started);
                ++Step;
                return;
            }
            Finish(R);return;
        }
'''+marker)
        # Sample the first normal world tick instead of beginning at the stable B screen.
        s=rep(s,'if(++Frames<30)return;', 'const bool EntryMovie=FParse::Param(FCommandLine::Get(),TEXT("WayfarerEntryMovie"));\n    if(++Frames<30&&!EntryMovie)return;')
        s=rep(s,'if(!HUD||++Age<35)return;', '++Age;if(!HUD||(!EntryMovie&&Age<35))return;')
        s=rep(s,'if(Age<90)return;', 'if(Age<90&&!EntryMovie)return;')
        s=rep(s,'StartTime=0,TimeError=0;', 'StartTime=0,TimeError=0,EarlyHold=0;')
        s=rep(s,'StartTime=R.GetWorld()->GetRealTimeSeconds();', '''if(EntryMovie){
                    EarlyHold=WFEntry::SinceFirstPresent();
                    Check(TEXT("native initial star chart from map pre-load"),WFEntry::IsCovering()&&WFEntry::WriteOpeningCapture(Directory));
                }
                StartTime=R.GetWorld()->GetRealTimeSeconds();''')
        s=rep(s,'if(TickIndex==41){','if(TickIndex==(EntryMovie?80:41)){')
        s=rep(s,'if(TickIndex==45){','if(TickIndex==(EntryMovie?84:45)){Check(TEXT("star chart yielded to real menu"),!WFEntry::IsCovering());')
        s=rep(s,'if(TickIndex<108)','const int MovieFrames=EntryMovie?135:108;\n            if(TickIndex<MovieFrames)')
        s=rep(s,'if(++TickIndex<=110)','if(++TickIndex<=MovieFrames+2)')
        s=rep(s,'I<108;++I','I<MovieFrames;++I')
        for old,new in [(30,69),(56,95),(94,129)]:
            s=rep(s,f'Keep({old},',f'Keep(EntryMovie?{new}:{old},')
        s=rep(s,'{"inputFrame",45},{"frameCount",108}', '''{"inputFrame",EntryMovie?84:45},{"frameCount",MovieFrames},{"earlyHoldSeconds",EarlyHold},{"openingWallSeconds",WFEntry::OpeningHold()},{"gateway",WFEntry::GatewayState()}''')
        s=rep(s,'Finish(R);return;\n        }\n\n        if(!Loading)', '''if(EntryMovie&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerExpectGateway")))
                Check(TEXT("native bootstrap protocol negotiation"),WFEntry::GatewayState()==TEXT("ready"));
            Finish(R);return;
        }

        if(!Loading)''') if 'Finish(R);return;\n        }\n\n        if(!Loading)' in s else s
        return '#include "WayfarerEntry.h"\n'+s
    edit(PR+'WayfarerPackageAudit.cpp', audit)


def stage(exe):
    visor.stage(exe)
    target=PACKAGE/ENTRY
    target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(EV/'SessionEntryStudy1006/local-entry-concept.png',target)
    r.BASE['hashes'][ENTRY.as_posix()]=r.digest(target)
    r.write(OUT/'isolated.json',r.BASE)


def media(folder,metrics):
    dest=OUT/'review'
    dest.mkdir(exist_ok=True)
    images=sorted(folder.glob('frame-*.png'))
    assert [p.name for p in images]==[f'frame-{n:04d}.png' for n in range(N)]
    opening=folder/'first-present.png'
    assert opening.exists() and 0<metrics['openingWallSeconds']<300
    w,h=Image.open(images[0]).size
    assert Image.open(opening).size==(w,h)
    # The pre-load screen is static while UE loads the map synchronously.
    # Hold its native screenshot for the measured interval up to the first world tick.
    hold=metrics['earlyHoldSeconds']
    video=dest/'launch-to-helm-1080p.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-framerate','30','-t',str(max(1/30,hold)),'-i',str(opening),
        '-framerate','30','-i',str(folder/'frame-%04d.png'),'-filter_complex','[0:v]setsar=1,format=yuv420p[a];[1:v]setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]',
        '-map','[v]','-c:v','libx264','-preset','veryfast','-crf','17','-movflags','+faststart',str(video)],check=True)
    # Separate still for players whose chat does not render MP4.
    sheet=Image.new('RGB',(1200,225))
    for i,p in enumerate([opening,images[69],images[129]]):
        with Image.open(p) as f:sheet.paste(f.convert('RGB').resize((400,225),Image.Resampling.LANCZOS),(400*i,0))
    sheet.save(dest/'sequence.jpg',quality=94)


if __name__=='__main__':
    prepare()
    with r.background_scope(OUT,task='Two-screen local launch and helm takeover'):
        exe=r.compile_client()
        stage(exe)
        if 'build' not in sys.argv:
            with r.acceptance_session():
                receipt=r.run(exe,'local',69,1080,FLAGS,SEED)
            media(OUT/'shipping/local',receipt['metrics'])

