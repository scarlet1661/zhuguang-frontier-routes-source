from isolate import OUT,LAB,HERE,store
import tempfile,sys,json,hashlib
from pathlib import Path
import public_landing,assemble
root=LAB.parent/'交付包/Antigravity-逐光美术/K01-FIRSTHAUL-GATE-DEPARTURE'
for line in (root/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
    if not line.strip():continue
    h,f=line.split(maxsplit=1);p=(root/f.lstrip('*')).resolve()
    assert p.is_relative_to(root.resolve()) and hashlib.sha256(p.read_bytes()).hexdigest()==h.lower()
sys.path.insert(0,str(root))
import run_gate_departure_sim as driver
def run(mode):
    selected=OUT/(mode+'-fixture/selection')
    def read(x):return (selected/x).read_text('utf-8-sig')
    s=read('WayfarerWorld.cpp')
    game=read('WayfarerGameRuntime.cpp')
    if mode=='crossing126':
        mem={}
        # Pre-bake check on the supplied baseline. The complete source will
        # be verified a second time from the assembled selection, below.
        mem,skipped=driver.apply_public_landing_in_memory(HERE,selected)
        assert not any('World.cpp' in p or 'GameRuntime' in p for p in skipped),skipped
        s=mem['WayfarerWorld.cpp']
        game=mem['WayfarerGameRuntime.cpp']
    attach=game.split('::AttachPlayer(')[1].split('::LandingRequired(')[0]
    assert 'if(Stations){' in attach and 'Stations->Advance(0.f,Game->Flight.State.Dock,&restoredFeet' in attach
    assert 'if(Stations&&!Game->Flight.State.Dock.IsEmpty())' not in attach
    body=driver.extract_advance_body(s)
    with tempfile.TemporaryDirectory() as temp:
        base=Path(temp);driver.HERE=base
        harness=Path('cpp_harness/gate_departure_harness.cpp')
        fixture=(root/harness).read_text('utf-8-sig')
        hook='    w.Reset(startXM, initBackOpen);'
        assert fixture.count(hook)==1
        (base/harness.parent).mkdir()
        build=base/'build'
        cases=[]
        for good in [False,True]:
            onload=hook+("""
    if(startXM>0.){FVector feet(0.,0.,-163.);w.SetShipOffsetX(startXM);w.Advance(0.f,"",&feet,false);}""" if good else '')
            (base/harness).write_text(fixture.replace(hook,onload),encoding='utf-8')
            report=driver.compile_and_run(body,base/'measure.json',build)
            legs=[v for v in report['cases'] if v['group'].startswith('G04')]
            hits=[v['start_x_m'] for v in legs if v['clipped_nose'] or v['clipped_wing']]
            print(good,len(legs),hits)
            assert len(legs)>4 and bool(hits)!=good
            cases.append(dict(restore=good,blocked=hits,cases=legs))
        print([(k['group'],k.get('interlock_violated')) for k in report['cases'][:3]])
        assert not any(v.get('interlock_violated') or v.get('clipped_nose') or v.get('clipped_wing') for v in report['cases'])
        store(OUT/'gate-restore127.json',dict(selection=mode,source=hashlib.sha256(body.encode()).hexdigest(),restored=report,negative=cases[0]))
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'crossing126')
