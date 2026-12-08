"""Run the game's clearance predicate with the actual cooked C00 pair enabled and disabled."""
import sys
from yard643 import L, Path, ref, read, write, flight_audit, probe

base=L/'Automation/Evidence/Environment669'
out=base/'manual-clearance/shipping'
normal=base/'normal/static.json'
seed=L/'Automation/Evidence/Crew368/shipping/720/crew368-state-107.json'
observer=Path(__file__).with_suffix('.inl')
paths=base/'manual-clearance/paths.json'

def identity():
    return dict(observer=ref(observer),paths=ref(paths),content=ref(normal),fixture=ref(seed))

def edit(name,raw):
    def vector(p):
        return 'FVector('+','.join(format(v,'.12g') for v in p)+')'
    cases=read(paths)['boxCentrePathsSiteCm']
    calls='\n'.join('Run(TEXT("'+key+'"),'+vector(a)+','+vector(b)+');' for key,(a,b) in cases.items())
    return observer.read_text('utf8').replace('/* PATHS */',calls).encode()

def validate(r):
    assert r['passed'] and not any(r[k] for k in ('personalSaveAccessed','osInput','nativeWindow'))
    m=r['presentationMetrics']
    assert m['passed'] and m['restored'] and len(m['cases'])==2

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    if sys.argv[1]=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=edit,marker='C00 cooked hull query 680')
    elif sys.argv[1]=='measure':
        probe.capture(out,normal,identity,validate,'MAIN680',seed=seed)
