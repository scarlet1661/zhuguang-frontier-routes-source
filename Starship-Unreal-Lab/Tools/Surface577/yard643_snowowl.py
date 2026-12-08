"""Capture C03 on the released mine pad, with an isolated parked test fixture."""
import sys
from yard643 import L,out as yard,normal,asset,probe,flight_audit,ref,read,write,Path

out=yard/'c03'
observer=Path(__file__).with_suffix('.inl')
ship=yard.parent/'Vessel459/native/20261111-155234-985967/snowowl.json'
arrival=yard.parent/'Session373/shipping/720/crew368-state-108.json'
seed=out/'snowowl-at-mine.json'

def identity():
    return dict(ship=ref(ship),landingFrame=ref(arrival),fixture=ref(seed),observer=ref(observer),base=ref(normal))

def validate(result):
    assert result['passed'] and not any(result[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
    m=result['presentationMetrics']
    assert m['passed'] and m['restored'] and len(m['samples'])==2
    assert [s['file'] for s in m['samples']]==['c03-parked.png','c03-ground-lift.png']

if __name__=='__main__':
    out.mkdir(exist_ok=True)
    if sys.argv[1]=='build':
        state=read(ship)
        assert state['stage']=='available'
        state['flight']=read(arrival)['flight']
        write(seed,state)
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
              edit_names={'WayfarerConsole603Audit.inl'},edit_source=lambda name,raw:observer.read_bytes(),
              marker='yard643 snowowl actual parked root')
    elif sys.argv[1] in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN643-C03',seed=seed,height=int(sys.argv[1]))
    else:raise SystemExit('build | 720 | 1080')
