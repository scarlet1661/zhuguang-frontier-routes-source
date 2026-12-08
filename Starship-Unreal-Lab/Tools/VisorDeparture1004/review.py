"""Build, stage and photograph the edge-visor on the existing K-01 helm save."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from SessionTitle1003 import review as r

OLD=r.OUT
OUT=r.EV/'VisorDeparture1004'
DELTA=OUT/'runtime'
PACKAGE=LAB/'Builds/Wayfarer-VisorB1004/Windows'
PRIVATE=Path('WayfarerRuntime/Private')

def replace_once(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new)

def compose():
    for src in (OLD/'runtime').rglob('*'):
        if not src.is_file():continue
        rel=src.relative_to(OLD/'runtime')
        dest=DELTA/rel
        if rel==PRIVATE/'WayfarerTitle316.inl':continue
        dest.parent.mkdir(parents=True,exist_ok=True)
        if rel==PRIVATE/'WayfarerClientHUD.cpp':
            s=src.read_text(encoding='utf-8-sig')
            s=replace_once(s,'AdvanceDeparture(FPlatformTime::Seconds())','AdvanceDeparture()')
            s=replace_once(s,'auto Found=AuditButtons.Find(Caption);','const bool Hold=Caption==TEXT("visor:press"),Release=Caption==TEXT("visor:release");auto Found=AuditButtons.Find(Hold||Release?FString(TEXT("title:resume")):Caption);')
            s=replace_once(s,'const auto Geometry=Target->GetCachedGeometry();const bool Down=', 'const auto Geometry=Target->GetCachedGeometry();if(Hold)return Target->OnKeyDown(Geometry,Accept).IsEventHandled();if(Release)return Target->OnKeyUp(Geometry,Accept).IsEventHandled();const bool Down=')
            s=replace_once(s,'if(!ClickAudit(TEXT("title:credits"))','if(!ClickAudit(TEXT("title:more"))||!ClickAudit(TEXT("title:credits"))')
            s=replace_once(s,'TitleActions[TitleIndex]==TEXT("credits");','TitleActions[TitleIndex]==TEXT("credits")&&Key(EKeys::Escape)&&!TitleMore;')
            s='#include "WayfarerCharacter.h"\n'+s
            dest.write_text(s,encoding='utf-8')
        elif rel==PRIVATE/'WayfarerPackageAudit.cpp':
            s=src.read_text(encoding='utf-8-sig')
            marker='        R.FixtureDirectory=Dir;Prepared=true;return true;'
            s=replace_once(s,marker,'''        if(Phase==69&&FParse::Param(Cmd,TEXT("WayfarerVisorMovie"))){
            GEngine->bUseFixedFrameRate=true;GEngine->FixedFrameRate=30.f;
            FApp::SetFixedDeltaTime(1./30.);FApp::SetUseFixedTimeStep(true);
        }
'''+marker)
            marker='        if(!Loading){'
            fragment=(Path(__file__).parent/'capture.inc').read_text(encoding='utf-8')
            s=replace_once(s,marker,fragment+'\n'+marker)
            dest.write_text(s,encoding='utf-8')
        else:shutil.copyfile(src,dest)
    r.OUT=OUT;r.DELTA=DELTA;r.BIN=OUT/'ordinary'

def stage(exe):
    old=Path(r.BASE['root'])
    rel_exe=Path(r.BASE['exe']).relative_to(old)
    hashes={}
    for name,sha in r.BASE['hashes'].items():
        rel=Path(name)
        assert not rel.is_absolute() and not {'..','saved','userdata','playerdata'}.intersection(p.lower() for p in rel.parts)
        if rel.suffix.lower()=='.pdb':continue
        target=PACKAGE/rel
        if rel==rel_exe:
            target.parent.mkdir(parents=True,exist_ok=True)
            if not target.exists() or r.digest(target)!=r.digest(exe):
                if target.exists():assert not os.path.samefile(target,old/rel)
                shutil.copy2(exe,target)
            hashes[name]=r.digest(exe)
        else:r.exact_link(old/rel,target);hashes[name]=sha
    for name in ['scrim','crown','left','right','chin']:
        src=OUT/'layers'/(name+'.png')
        rel=Path('WayfarerCandidate/Content/Slate/VisorDeparture')/src.name
        target=PACKAGE/rel
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,target)
        hashes[rel.as_posix()]=r.digest(src)
    r.BASE=dict(r.BASE,root=str(PACKAGE),exe=str(PACKAGE/rel_exe),hashes=hashes)
    r.write(OUT/'isolated.json',r.BASE)
    # An ordinary launch of this isolated package opens the same disposable helm view.
    profile=PACKAGE/'WayfarerCandidate/PlayerData/campaign-unreal.json'
    profile.parent.mkdir(parents=True,exist_ok=True)
    if not profile.exists():
        with profile.open('xb') as dest:
            dest.write((OLD/'shipping/helm-write/view-checkpoint.json').read_bytes())

def media(folder):
    review=OUT/'review';review.mkdir(exist_ok=True)
    frames=sorted(folder.glob('frame-*.png'))
    assert [p.name for p in frames]==[f'frame-{n:04}.png' for n in range(108)]
    src=str(folder/'frame-%04d.png')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','30','-i',src,'-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(review/'helm-takeover-1080p.mp4')],check=True)
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','30','-i',src,'-vf','fps=20,scale=800:-2:flags=lanczos','-c:v','libwebp_anim','-quality','75','-loop','0',str(review/'helm-takeover.webp')],check=True)

if __name__=='__main__':
    r.prepare();compose()
    with r.background_scope(OUT,task='B visor helm takeover'):
        exe=r.compile_client()
        stage(exe)
        with r.acceptance_session():
            folder=OUT/'shipping/helm-movie'
            checks=r.run(exe,'helm-movie',69,1080,['-WayfarerViewRead','-WayfarerViewSeat','-WayfarerViewSpace','-WayfarerVisorMovie'],OLD/'shipping/helm-write/view-checkpoint.json')
            for case,phase in [('new',68),('protected',71)]:
                # The clock-only revision leaves the menu actions and protection checks identical.
                prior=OUT/'shipping'/case/'receipt.json'
                if not prior.is_file() or not r.load(prior)['passed']:r.run(exe,case,phase,720)
        media(folder)
        r.write(OUT/'verified.json',dict(binary=r.digest(exe),metrics=checks['metrics'],client='Shipping',frames=108,fps=30))
