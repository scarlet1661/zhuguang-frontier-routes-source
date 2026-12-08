"""Fixed patrol comparison, with campaign restoration through the real UI."""
import ctypes
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('patrol334base',LAB/'Tools/Patrol334/flight_audit.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
core.OUT = LAB/'Automation/Evidence/Review383/comparison'

def prepare():
    assert core.sha(core.ART/'SHA256SUMS.txt') == core.EXPECTED
    entries = dict(line.split('  ',1)[::-1] for line in (core.ART/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines())
    assert len(entries)==55
    assert all(core.sha(core.ART/n)==h for n,h in entries.items())
    assert {p.relative_to(core.ART).as_posix() for p in core.ART.rglob('*') if p.is_file()} == set(entries)|{'SHA256SUMS.txt'}
    original = (LAB/'Tools/Patrol334/PatrolAudit.inl').read_text('utf-8-sig')
    needle = '        return Make({{"passed",true},{"arrival",P.Elapsed},{"samples",Samples}});'
    assert original.count(needle)==1
    replacement = '''        const double Arrival=P.Elapsed;
        if(!Hud->ClickAuditButton(TEXT("practice:back"))||R.PursuitPractice.IsSet()||R.DrillEngineer)
            return Fail(TEXT("leave practice through UI and restore campaign"));
        if(!FFileHelper::LoadFileToString(After,*R.Save->Path())||After!=SaveBefore||
           !Hud->ClickAuditButton(TEXT("title:resume")))return Fail(TEXT("campaign unchanged and real resume"));
        return Make({{"passed",true},{"arrival",Arrival},{"samples",Samples},{"campaignRestored",true}});'''
    (HERE/'PatrolAudit.inl').write_text(original.replace(needle,replacement),encoding='utf-8')
    core.write(core.OUT/'frozen.json',dict(task='MAIN383',packageSHA=core.EXPECTED,files=56,
        oldCandidateFailure='Automation/Evidence/Patrol334/720/phase-80.json',
        fix='Exit the practice and resume the synthetic campaign before the existing save-and-exit assertion.',
        productionChanged=False))

if __name__=='__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    action=sys.argv[1]
    if action=='build':
        assert not (core.OUT/'build.json').exists(), 'Candidate is immutable after a completed build'
        core.build(prepare=prepare,audit=HERE/'PatrolAudit.inl')
    elif action in ('720','1080'):
        assert not (core.OUT/action/'measured.json').exists(), 'Do not repeat a completed capture'
        core.render(int(action))
    elif action=='measure':
        # The existing luminance method remains unchanged; only use this run's PNGs.
        sys.path.insert(0,str(LAB/'Tools/Patrol334'))
        import measure
        measure.OUT=core.OUT
        rows=measure.measure(720)+measure.measure(1080)
        core.write(core.OUT/'photometry.json',dict(units='display-linear relative luminance from sRGB PNG',samples=rows))
        measure.sheet()
        print(json.dumps(rows,ensure_ascii=False))
    else:
        raise ValueError(action)
