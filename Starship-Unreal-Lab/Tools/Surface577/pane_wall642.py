"""Observe local wall contribution without changing the published glass or cooking a package."""
import sys
from pathlib import Path
from diagnose import L,read,write,ref
sys.path.insert(0,str(L/'Tools/Cabin606'))
import probe
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
from Patrol334 import flight_audit

out=L/'Automation/Evidence/Canopy642'
normal=out.parent/'BerthContact641/normal/static.json'
seed=out.parent/'Crew368/shipping/720/crew368-state-107.json'
observer=Path(__file__).with_suffix('.inl')


def identity():
    return dict(normal=ref(normal),geometry=ref(out/'hangar-paths.json'),observer=ref(observer),seed=ref(seed),
                task='MAIN642',testOnly=True)


def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=result['presentationMetrics']
    assert m['passed'] and m['restored'] and m['normalEntry'] and m['testOnly']
    rows=m['samples']
    assert [r['visible'] for r in rows]==[True,False,True]
    assert [r['file'] for r in rows]==['wall-present.png','wall-absent.png','wall-restored.png']
    assert all(all(r[k]==rows[0][k] for k in ('eye','rotation','fov','exposure','wall','wallLocation')) for r in rows)


if __name__=='__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    if sys.argv[1]=='build':
        write(out/'plan.json',plan.create([Path(__file__),observer],task='MAIN642',test_only=True,impacts=['visual','audit'],
              surfaces=1,scope_review='One camera: a two-wall reflected boundary, toggle the wall and restore, same exposure.'))
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
             edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),
             marker='canopy642 reflected wall isolation')
    elif sys.argv[1]=='capture':
        probe.capture(out,normal,identity,validate,'MAIN642',seed=seed)
    else:
        raise SystemExit('build | capture')
