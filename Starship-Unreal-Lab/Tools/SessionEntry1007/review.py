"""Stage a live star-chart arrival in the same local Shipping selection as SessionEntry1006."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
from art import export

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
sys.path.insert(0, str(LAB / 'Tools'))
from SessionEntry1006 import review as previous

r, visor = previous.r, previous.visor
BASE = previous.OUT
OUT = r.EV / 'SessionEntry1007'
PACKAGE = LAB / 'Builds/Wayfarer-SessionEntry1007/Windows'
rep = visor.replace_once


def prepare():
    r.prepare()
    r.OUT = visor.OUT = OUT
    r.DELTA = OUT / 'runtime'
    r.BIN = OUT / 'ordinary'
    visor.PACKAGE = PACKAGE
    shutil.copytree(BASE / 'runtime', r.DELTA, dirs_exist_ok=True)
    shutil.copytree(BASE / 'layers', OUT / 'layers', dirs_exist_ok=True)
    src = BASE / 'runtime' / previous.PR
    dest = r.DELTA / previous.PR
    def edit(name, change):
        (dest / name).write_text(change((src / name).read_text(encoding='utf-8-sig')), encoding='utf-8')
    def module(s):
        s = '#include "Rendering/SlateRenderer.h"\n#include "Rendering/DrawElements.h"\n#include "Widgets/SLeafWidget.h"\n#include "Misc/CoreDelegates.h"\n#include "Misc/ConfigCacheIni.h"\n' + s
        start = s.index('    static TArray<FColor> OpeningPixels;')
        end = s.index('    static void DiscoverServer()')
        s = s[:start] + (HERE / 'chart.inc').read_text() + (HERE / 'capture.inc').read_text() + '''
    void LoadingStep(){Pulse();}
    float Arrival(){return Screen.IsValid()?Travel:1.f;}

''' + s[end:]
        start = s.index('        Used=true;')
        end = s.index('        DiscoverServer();', start)
        s = s[:start] + '''        LetterTexture.Reset(FImageUtils::ImportFileAsTexture2D(FPaths::ProjectContentDir()/TEXT("Slate/SessionEntry/lettering.png")));
        if(!LetterTexture.IsValid()){Art.Reset();UE_LOG(LogTemp,Error,TEXT("Missing entry lettering"));return;}
        Used=true;
        if(GConfig)GConfig->GetBool(TEXT("WayfarerInterface"),TEXT("ReducedMotion"),Calm,GGameUserSettingsIni);
        Brush.SetResourceObject(Art.Get());Brush.DrawAs=ESlateBrushDrawType::Image;Brush.ImageSize=FVector2f(1280,720);
        Letters.SetResourceObject(LetterTexture.Get());Letters.DrawAs=ESlateBrushDrawType::Image;Letters.ImageSize=FVector2f(540,810);
        Screen=SNew(SEntryPlot);
        Viewport->AddViewportWidgetContent(Screen.ToSharedRef(),1000);
        Window->SlatePrepass(FSlateApplication::Get().GetApplicationScale());
        Start=FPlatformTime::Seconds();Pulse();
        FlushUpdates=FCoreDelegates::OnAsyncLoadingFlushUpdate.AddStatic(&Pulse);
''' + s[end:]
        s = rep(s,'Screen.Reset();Brush.SetResourceObject(nullptr);', '''FCoreDelegates::OnAsyncLoadingFlushUpdate.Remove(FlushUpdates);
        Screen.Reset();Letters.SetResourceObject(nullptr);LetterTexture.Reset();Brush.SetResourceObject(nullptr);''')
        s = rep(s,'        ViewReadyOnTick=ViewReady;', '''        Calm=ReducedMotion;
        if(!WorldClock){WorldClock=true;Epoch=SinceFirstPresent()-World->GetRealTimeSeconds();
            FCoreDelegates::OnAsyncLoadingFlushUpdate.Remove(FlushUpdates);}
        Clock=Epoch+World->GetRealTimeSeconds();
        Screen->Invalidate(EInvalidateWidgetReason::Paint);
        ViewReadyOnTick=ViewReady;''')
        begin = s.index('        const float T=ReducedMotion?')
        end = s.index('    double OpeningHold()',begin)
        return s[:begin] + '''        Travel=ReducedMotion?1.f:FMath::Clamp(float((Now-Fade)/1.0),0.f,1.f);
        if(Travel>=1.f)Dismiss();
    }
''' + s[end:]
    edit('WayfarerRuntime.cpp',module)
    edit('WayfarerEntry.h',lambda s:rep(s,'bool WriteOpeningCapture(', 'void LoadingStep();\n    float Arrival();\n    bool SaveOpeningFrames('))
    def runtime(s):
        for needle in ['auto Initial=Save->Load();', '    if(!Stations->ConfigureMineWorksite563()', '    if(!InitializeVesselPresentation()']:
            if needle.startswith('auto'):
                s = rep(s,needle,needle+'WFEntry::LoadingStep();')
            else:
                s = rep(s,needle,'    WFEntry::LoadingStep();\n'+needle)
        return s
    edit('WayfarerGameRuntime.cpp',runtime)
    def hud(s):
        marker='if(Runtime.IsValid())WFEntry::Advance(Runtime->GetWorld(),Runtime->Player&&Runtime->Player->Controller&&TitleSurface.IsValid(),Motion->Reduced);'
        return rep(s,marker,'const bool Arriving=WFEntry::IsCovering();\n        '+marker+'''
        if(Arriving&&DepartureTime<0&&TitleSurface.IsValid()){
            const FVector2D Shift[]={{0,0},{0,-23},{-38,0},{38,0},{0,26}};
            const float Begin[]={.24f,.55f,.37f,.37f,.56f},End[]={.70f,.87f,.91f,.91f,.98f};
            for(int i=0;i<5;++i)if(VisorLayers[i].IsValid()){
                const float U=FMath::SmoothStep(0.f,1.f,(WFEntry::Arrival()-Begin[i])/(End[i]-Begin[i]));
                VisorLayers[i]->SetRenderOpacity(U);
                VisorLayers[i]->SetRenderTransform(FSlateRenderTransform(FVector2D(Shift[i]*(1.f-U))));
            }
        }''')
    edit('WayfarerClientHUD.cpp',hud)
    edit('WayfarerPackageAudit.cpp',lambda s:rep(rep(s,'WFEntry::IsCovering()&&WFEntry::WriteOpeningCapture(Directory)','WFEntry::IsCovering()'),
         '            Check(TEXT("movie inspection poses")','            if(EntryMovie)Check(TEXT("native loading presentation samples"),WFEntry::SaveOpeningFrames(Directory));\n            Check(TEXT("movie inspection poses")'))
    export(OUT/'art')


def stage(exe):
    visor.stage(exe)
    for name in ['entry.png','lettering.png']:
        rel=previous.ENTRY.parent/name
        path=PACKAGE/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(OUT/'art'/name,path)
        r.BASE['hashes'][rel.as_posix()]=r.digest(path)
    r.write(OUT/'isolated.json',r.BASE)


def media(folder,metrics):
    review=OUT/'review'
    review.mkdir(exist_ok=True)
    times=json.loads((folder/'opening-times.json').read_text('utf-8-sig'))
    hold=metrics['earlyHoldSeconds']
    files=sorted(folder.glob('opening-*.png'))
    frames=sorted(folder.glob('frame-*.png'))
    assert len(files)==len(times) and len(frames)==previous.N and hold>=times[-1]
    boundaries=[0,*times[1:],hold]
    playlist=['ffconcat version 1.0']
    for i,p in enumerate(files):
        playlist.extend([f"file '{p.name}'",'option framerate 60',f'duration {boundaries[i+1]-boundaries[i]:.6f}'])
    playlist.extend([f"file '{files[-1].name}'",'option framerate 60'])
    seq=folder/'opening.ffconcat'
    seq.write_text('\n'.join(playlist)+'\n',encoding='ascii')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-safe','0','-i',str(seq),'-framerate','30','-i',str(folder/'frame-%04d.png'),
                    '-filter_complex',f'[0:v]fps=30,trim=duration={hold:.6f},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[a];[1:v]setsar=1,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]',
                    '-map','[v]','-c:v','libx264','-preset','veryfast','-crf','17','-movflags','+faststart',str(review/'launch-to-helm-1080p.mp4')],check=True)
    sheet=Image.new('RGB',(1200,225))
    for n,filename in enumerate([files[0],frames[16],frames[129]]):
        with Image.open(filename) as image:
            sheet.paste(image.convert('RGB').resize((400,225),Image.Resampling.LANCZOS),(400*n,0))
    sheet.save(review/'sequence.jpg',quality=94)


if __name__=='__main__':
    prepare()
    with r.background_scope(OUT,task='Live star chart to restored helm view'):
        exe=r.compile_client()
        stage(exe)
        with r.acceptance_session():
            result=r.run(exe,'local',69,1080,previous.FLAGS,previous.SEED)
        media(OUT/'shipping/local',result['metrics'])
