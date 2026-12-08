"""Check whether the support is legible from a player-operated S0 berth orbit."""
from tank_feet647 import out as feet, L, Path, normal, seed, probe, sys, ref, read, write
from hangar646 import flight_audit

out=feet.parent/'orbit'
source=Path(__file__).with_suffix('.inl')
def identity():
    return dict(base=ref(normal),observer=ref(source),fixture=ref(seed),bundle=ref(feet/'bundle/files.json'))
def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=result['presentationMetrics'];a,b=m['samples']
    assert m['passed'] and not a['visible'] and b['visible'] and a['port']==b['port']=='outer_hub'
    assert all(a[k]==b[k] for k in ('eye','rot','fov'))
if __name__=='__main__':
    if sys.argv[1]=='build':
        out.mkdir(exist_ok=True)
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:source.read_bytes(),marker='tank647 normal orbit')
    elif sys.argv[1]=='share':
        from gallery648 import out as gallery, observer
        from tank_lod647 import retained
        assert source.read_text('utf8').replace('Map Console603(','Map TankOrbit647(') in observer.read_text('utf8')
        assert read(gallery/'inputs.json')['observer']==ref(observer)
        assert read(gallery/'build/build.json')['hostRestored']
        out.mkdir(exist_ok=True);(out/'build').mkdir(exist_ok=True)
        for name in ('build.json',probe.EXE.name):
            retained(gallery/'build'/name,out/'build'/name)
        write(out/'inputs.json',identity())
    else:
        probe.capture(out,normal,identity,validate,'MAIN647-orbit',bundle=feet/'bundle',seed=seed,height=int(sys.argv[1]))
