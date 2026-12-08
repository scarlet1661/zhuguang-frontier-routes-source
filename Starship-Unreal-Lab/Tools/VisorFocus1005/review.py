"""Local lens pass over the accepted B visor. Reuse the unmodified HUD art and camera fixture."""
import shutil
import sys
from pathlib import Path

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from VisorDeparture1004 import review as visor

r=visor.r
BASE=visor.OUT
OUT=r.EV/'VisorFocus1005'
DELTA=OUT/'runtime'
PACKAGE=LAB/'Builds/Wayfarer-VisorFocus1005/Windows'
PRIVATE=Path('WayfarerRuntime/Private')
CHARACTER=PRIVATE/'WayfarerCharacter.cpp'

def prepare():
    src=BASE/'runtime'
    shutil.copytree(src,DELTA,dirs_exist_ok=True)
    changes={
        'WayfarerRuntime/Public/WayfarerCharacter.h':(
            '    AWayfarerCharacter();',
            '    AWayfarerCharacter();\n    virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;\n    double VisorFocusReleaseAt=-1.;'),
        str(CHARACTER.as_posix()):(
            'void AWayfarerCharacter::SetupPlayerInputComponent(',
            (Path(__file__).parent/'near-focus.inc').read_text(encoding='utf-8')+'\nvoid AWayfarerCharacter::SetupPlayerInputComponent('),
        str((PRIVATE/'WayfarerTitle316.inl').as_posix()):(
            'DepartureTime=Runtime->GetWorld()->GetRealTimeSeconds();AdvanceDeparture();',
            'DepartureTime=Runtime->GetWorld()->GetRealTimeSeconds();\n            if(Runtime->Player)Runtime->Player->VisorFocusReleaseAt=DepartureTime;\n            AdvanceDeparture();')}
    pinned=r.load(r.EV/'K01Release1000/production-selection.json')['sourcePaths']
    for name,(old,new) in changes.items():
        path=DELTA/name
        source=path if path.is_file() else LAB/pinned[name]
        assert r.digest(source)==r.load(BASE/'ordinary/build.json')['sourceHashes'][name],name
        text=source.read_text(encoding='utf-8-sig')
        path.write_text(visor.replace_once(text,old,new),encoding='utf-8')
    shutil.copytree(BASE/'layers',OUT/'layers',dirs_exist_ok=True)
    r.OUT=visor.OUT=OUT
    r.DELTA=DELTA;r.BIN=OUT/'ordinary';visor.PACKAGE=PACKAGE

if __name__=='__main__':
    r.prepare();prepare()
    with r.background_scope(OUT,task='Close helm instruments refocus on Continue'):
        exe=r.compile_client()
        visor.stage(exe)
        with r.acceptance_session():
            check=r.run(exe,'helm-movie',69,1080,['-WayfarerViewRead','-WayfarerViewSeat','-WayfarerViewSpace','-WayfarerVisorMovie'],visor.OLD/'shipping/helm-write/view-checkpoint.json')
        visor.media(OUT/'shipping/helm-movie')
        r.write(OUT/'capture.json',dict(binary=r.digest(exe),metrics=check['metrics'],frames=108,fps=30))
