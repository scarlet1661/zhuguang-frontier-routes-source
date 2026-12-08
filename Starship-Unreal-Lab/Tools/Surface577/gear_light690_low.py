"""A second, lower light calibration at exactly the accepted MAIN687 position and cone."""
import sys
import gear_light690 as high
from gear_light690 import L, Path, read, write, ref, seed, probe, flight_audit, normal, validate as validate_high

out=high.out/'low'

def identity():
    return dict(high.identity(),low=ref(Path(__file__)))

def edit(name,raw):
    code=high.edit(name,raw)
    if name=='WayfarerPackageAudit.cpp':
        return code
    replacements={
        b'Haven gear690 low work light':b'Haven gear690 calibrated light',
        b'0,600,2100,0':b'0,4,16,48,0',
        b'Step==1||Step==2':b'Step>=1 && Step<=3',
        b'TEXT("gear-600cd.png"),TEXT("gear-2100cd.png")':b'TEXT("gear-4cd.png"),TEXT("gear-16cd.png"),TEXT("gear-48cd.png")',
        b'++Step==4':b'++Step==5'}
    for old,new in replacements.items():
        assert code.count(old)==1
        code=code.replace(old,new)
    return code

def validate(result):
    assert result['passed'] and not any(result[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
    samples=result['presentationMetrics']['samples']
    assert [s['cd'] for s in samples]==[0,4,16,48,0]
    assert all(sample[k]==samples[0][k] for sample in samples for k in ('bindings','eye','rot','fov','exposure','head','aim'))
    assert samples[0]['bindings']==read(high.out/'720/phase-108.json')['presentationMetrics']['samples'][0]['bindings']

if __name__=='__main__':
    if sys.argv[1]=='build':
        out.mkdir(exist_ok=True)
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker='Haven gear690 calibrated light')
    elif sys.argv[1] in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN690 calibrated service light',seed=seed,height=int(sys.argv[1]))
