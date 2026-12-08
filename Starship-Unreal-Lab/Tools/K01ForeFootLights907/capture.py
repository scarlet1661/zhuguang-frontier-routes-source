"""Tune and film two inspection lights alongside the original 22 cd foreleg key."""
import argparse
import os
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootViews906 import capture as angles

cycle=angles.cycle
game=cycle.game
OUT=angles.OUT.parent/HERE.name
VIEWS=(*angles.VIEWS,'cycle')
POSES=(0,25,39,50)
FRONT=(16,44,100,160)
BAY=(2.5,6,15,32)


def build():
    key=cycle.lamp.basis.observe.OWNER
    folder=angles.OUT/'observer'
    path=folder/Path(key).name
    assert game.digest(path)==game.read(folder/'build.json')['sourceHashes'][key]
    source=path.read_text('utf8')
    start=source.index('        constexpr int Half = 50')
    base=source.index('        static TWeakObjectPtr<USpotLightComponent> Lamp;',start)
    end=source.index('        if(!Warm){',base)
    cameras=source.index('        const FVector Eyes[]=',end)
    flags='''        static const bool Calibrate=FPlatformMisc::GetEnvironmentVariable(TEXT("WF_GEAR907_PASS"))==TEXT("calibrate");
        constexpr int Half=50, PerView=101;
        const int Poses[]={0,25,39,50};
        const int SampleCount=Calibrate ? 32 : 4*PerView;
        const int ViewId=Calibrate ? Step/16 : Step/PerView;
        const int Level=(Step/4)%4;
        const int Frame=Calibrate ? Poses[Step%4] : Step%PerView;
        const double LandingSample=FMath::Abs(Frame-Half)/double(Half);
'''
    code=(HERE/'lights.inl').read_text('utf8')
    source=source[:start]+flags+source[base:end]+code+'\n'+source[cameras:]
    source=source.replace('FVector(300,415,-140) }','FVector(300,415,-140),FVector(762,382,-154) }')
    source=source.replace('FVector(516,181,-95) }','FVector(516,181,-95),FVector(538,181,-83) }')
    source=source.replace('46.f,96.f,55.f','46.f,96.f,55.f,58.f')
    source=source.replace('Frame==0 ? 90 : 5','Step==0 ? 90 : (Calibrate || Frame==0 ? 20 : 5)')
    source=source.replace('TEXT("under"),TEXT("rear")','TEXT("under"),TEXT("rear"),TEXT("cycle")')
    source=source.replace('Name=FString::Printf(TEXT("%s-%03d.png"),Labels[ViewId],Frame);',
        'Name=Calibrate ? FString::Printf(TEXT("%s-%d-%03d.png"),Labels[ViewId],Level,Frame) : FString::Printf(TEXT("%s-%03d.png"),Labels[ViewId],Frame);')
    source=source.replace('{"lightCd",Lamp->Intensity}', '{"lightCd",Lamp->Intensity},{"frontCd",Front->Intensity},{"bayCd",Bay->Intensity},{"frontPos",Front->GetComponentLocation().ToString()},{"bayPos",Bay->GetComponentLocation().ToString()}')
    source=source.replace('Lamp->DestroyComponent();','Lamp->DestroyComponent(); Front->DestroyComponent(); Bay->DestroyComponent();')
    return cycle.lamp.build_observer(source,OUT/'observer')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['calibrate','motion'])
    parser.add_argument('--front',type=int,choices=range(4))
    parser.add_argument('--bay',type=int,choices=range(4))
    args=parser.parse_args()
    trial=args.mode=='calibrate'
    if not trial and (args.front is None or args.bay is None):
        parser.error('choose both lights from the calibration photographs')
    os.environ['WF_GEAR907_PASS']=args.mode
    os.environ['WF_GEAR907_FRONT']=str(args.front or 0)
    os.environ['WF_GEAR907_BAY']=str(args.bay or 0)
    if trial:
        shots=[(v,i,i,f,f'{v}-{i}-{f:03}.png') for v in VIEWS[:2] for i in range(4) for f in POSES]
        dest=OUT/'calibration'
    else:
        shots=[(v,args.front,args.bay,f,f'{v}-{f:03}.png') for v in VIEWS for f in range(101)]
        dest=OUT/f'motion-f{args.front}-b{args.bay}'
    baseline={}
    for old in (cycle.OUT,angles.OUT):
        folder=Path(game.read(old/'result.json')['directory'])
        rows=game.read(folder/'phase-110.json')['presentationMetrics']['samples']
        baseline.update({row['file']:row for row in rows})

    def validate(metrics):
        assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
        for row,(v,front,bay,f,name) in zip(metrics['samples'],shots,strict=True):
            assert row['file']==name and (row['frontCd'],row['bayCd'])==(FRONT[front],BAY[bay])
            assert row['frontPos']=='X=759.000 Y=104.000 Z=-145.000' and row['bayPos']=='X=574.000 Y=169.000 Z=-145.000'
            ref=baseline[f'{v}-{f:03}.png']
            assert all(row[k]==ref[k] for k in ('camera','rotation','fov','exposure','landing','lightCd','lampPosition','lightShadows','dockedAt','vpWidth','vpHeight'))
            assert all(row['meshParts'][k]==p for k,p in ref['meshParts'].items() if k.startswith('BayGear'))
    cycle.run_cycle(dest,build,[shot[-1] for shot in shots],validate)

if __name__=='__main__':
    main()
