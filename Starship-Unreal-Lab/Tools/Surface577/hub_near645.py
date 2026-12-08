"""Fill only the two near-berth frames after orbital_arrive hands off to local flight."""
import sys
from pathlib import Path
from hub_sightline645 import L,out as base,seed,normal,observer,flight_audit,probe,read,write,ref

out=base/'local'
def identity():
    return dict(base=ref(normal),fixture=ref(seed),observer=ref(observer),delta=ref(Path(__file__)))

def near_observer(name,raw):
    code=observer.read_text(encoding='utf-8')
    for old,new in [
        ('hub645 actual seated arrival','hub645 local berth sightline'),
        ('static int Next=0;','static int Next=1;'),
        ('Snap.Phase!=TEXT("orbital_arrive")','G.LocalSceneContext()!=TEXT("outer_hub")'),
        ('if(Docked)Next=3;','if(Docked)return Finish(false);'),
        ('if(Next==3&&!Docked)return {};','if(Next==3)return Docked?Finish(true):Map();')]:
        assert code.count(old)==1
        code=code.replace(old,new)
    return code.encode()

def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=result['presentationMetrics']
    assert m['arrived'] and m['passed'] and [s['file'] for s in m['samples']]==['seat-300.png','seat-95.png']
    for r,t in zip(m['samples'],(300,95)):
        assert 0<r['rangeM']<=t and not r['external'] and r['seated'] and not r['dock']

if __name__=='__main__':
    if sys.argv[1]=='build':
        out.mkdir(exist_ok=True)
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=near_observer,marker='hub645 local berth sightline')
    elif sys.argv[1]=='capture':
        probe.capture(out,normal,identity,validate,'MAIN645-local',seed=seed)
    else:
        raise SystemExit('build | capture')
