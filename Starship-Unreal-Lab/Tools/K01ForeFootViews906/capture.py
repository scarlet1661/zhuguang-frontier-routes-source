"""Capture three fixed belly angles of MAIN905's lit right foreleg cycle."""
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootCycle905 import capture as cycle

game=cycle.game
OUT=cycle.OUT.parent/HERE.name
# Ship-space eyes, targets, and horizontal fields of view in degrees.
VIEWS={
    'front': ((832,186,-147),(533,180,-91),46),
    'under': ((564,151,-157),(557,180,-52),96),
    'rear': ((300,415,-140),(516,181,-95),55),
}
FILES=[f'{view}-{i:03}.png' for view in VIEWS for i in range(101)]


def build():
    key=cycle.lamp.basis.observe.OWNER
    folder=cycle.OUT/'observer'
    audit=folder/Path(key).name
    assert game.digest(audit)==game.read(folder/'build.json')['sourceHashes'][key]
    source=audit.read_text('utf8')
    a=source.index('        constexpr int Half = 50')
    b=source.index('        Pilot.Camera->bUsePawnControlRotation',a)
    block=source[a:b]
    block=block.replace('SampleCount = Half*2+1;', '''PerView = Half*2+1, SampleCount = 3*PerView;
        const int ViewId=Step/PerView, Frame=Step%PerView;''')
    block=block.replace('Abs(Step-Half)','Abs(Frame-Half)').replace('Step==','Frame==')
    def vec(point):
        return 'FVector('+','.join(map(str,point))+')'
    eyes=','.join(vec(v[0]) for v in VIEWS.values())
    aims=','.join(vec(v[1]) for v in VIEWS.values())
    fovs=','.join(str(v[2])+'.f' for v in VIEWS.values())
    block=block[:block.index('        const FVector Eye(')]+f'''        const FVector Eyes[]={{ {eyes} }}, Aims[]={{ {aims} }};
        const float Fields[]={{ {fovs} }};
        const FVector Eye=Eyes[ViewId], Aim=Aims[ViewId];
        const FRotator Angle=(Aim-Eye).Rotation();
        const float HFov=Fields[ViewId];
'''
    source=source[:a]+block+source[b:]
    source=source.replace('if (++Warm<(Step==0 ? 90 : 5))','if (++Warm<(Frame==0 ? 90 : 5))',1)
    names=','.join('TEXT("'+name+'")' for name in VIEWS)
    source=source.replace('Name=FString::Printf(TEXT("cycle-%03d.png"),Step);',
                          'const TCHAR* Labels[]={'+names+'};\n            Name=FString::Printf(TEXT("%s-%03d.png"),Labels[ViewId],Frame);',1)
    return cycle.lamp.build_observer(source,OUT/'observer')


def validate(metrics):
    assert metrics['passed'] and metrics['normalEntry'] and metrics['normalSessionUnchanged']
    rows=metrics['samples']
    assert [row['file'] for row in rows]==FILES
    original=Path(game.read(cycle.OUT/'result.json')['directory'])
    reference=game.read(original/'phase-110.json')['presentationMetrics']['samples']
    keys=('landing','lightCd','lampPosition','lightShadows','vpWidth','vpHeight','exposure','dockedAt')
    for n,(name,(eye,target,fov)) in enumerate(VIEWS.items()):
        shots=rows[n*101:(n+1)*101]
        location='X=%.3f Y=%.3f Z=%.3f'%eye
        for s,old in zip(shots,reference,strict=True):
            assert s['camera']==location and s['rotation']==shots[0]['rotation'] and s['fov']==fov, name
            assert all(s[k]==old[k] for k in keys)
            assert all(s['meshParts'][k]==part for k,part in old['meshParts'].items() if k.startswith('BayGear'))


if __name__=='__main__':
    cycle.run_cycle(OUT,build,FILES,validate)
