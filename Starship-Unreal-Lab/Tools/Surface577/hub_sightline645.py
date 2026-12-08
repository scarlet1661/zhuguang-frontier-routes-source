"""Measure normal cockpit approach and a player-reachable berth look-back before a bay is added."""
import sys
from pathlib import Path
from diagnose import L, read, ref, write
sys.path.insert(0,str(L/'Tools/Cabin606'))
import probe
sys.path.insert(0,str(L/'Tools'))
from Patrol334 import flight_audit
from Workflow import plan

evidence=L/'Automation/Evidence'
out=evidence/'Hub645'
route=evidence/'CrewModule617/reference-query/phase-108.json'
normal=evidence/'BerthContact641/normal/static.json'
seed=out/'relay-berth.json'
observer=Path(__file__).with_suffix('.inl')

def identity():
    return dict(base=ref(normal),route=ref(route),fixture=ref(seed),observer=ref(observer))

def validate(result):
    m=result['presentationMetrics']
    assert result['passed'] and m['passed'] and m['arrived']
    assert not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    rows=m['samples']
    assert [s['file'] for s in rows[-2:]]==['berth-seat.png','berth-orbit-toward-hall.png']
    assert all(r['seated'] and not r['external'] for r in rows[:-1]) and rows[-1]['external']
    assert all(r['phase']=='orbital_arrive' and not r['dock'] for r in rows[:-2])

if __name__=='__main__':
    if sys.argv[1]=='build':
        out.mkdir(exist_ok=True)
        m=read(route)['presentationMetrics']
        assert m['passed'] and m['naturalTime'] and not m['personalSaveAccessed']
        sample,=[s for s in m['samples'] if s['file']=='relay-berth.png']
        assert sample['state']['flight']['dock']=='silent_relay'
        write(seed,sample['state'])
        write(out/'inputs.json',identity())
        write(out/'plan.json',plan.create([Path(__file__),observer],task='MAIN645',test_only=True,
              impacts=['audit','visual'],surfaces=2,scope_review='One synthetic last leg, cockpit on approach, one user orbit at dock. Existing default exterior evidence reused.'))
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),
            marker='hub645 actual seated arrival')
    elif sys.argv[1]=='capture':
        probe.capture(out,normal,identity,validate,'MAIN645',seed=seed,height=int(sys.argv[2]))
    else:
        raise SystemExit('build | capture <height>')
