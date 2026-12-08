"""Compare the serialized cubemap on the original camera marks, with no scene capture."""
import sys
from pathlib import Path
import canopy_local657 as trial
from canopy_static657 import folder as assets, material
from pane_wall642 import L, flight_audit, probe, read, ref, seed, write

out = trial.out/'static-client'


def identity():
    return dict(binaryDriver=ref(Path(__file__)), observer=ref(trial.cpp),
                seed=ref(seed), baseline=ref(trial.normal), bundle=ref(assets/'bundle/files.json'))


def edit(name, raw):
    if name == 'WayfarerPackageAudit.cpp':
        return raw
    code = trial.cpp.read_text('utf-8')
    code = code.replace(' static USceneCaptureComponentCube* Probe=nullptr;','')
    code = code.replace('TStrongObjectPtr<UMaterialInstanceDynamic>', 'TStrongObjectPtr<UMaterialInterface>')
    code = code.replace('       if(Probe)Probe->DestroyComponent();','')
    code = code.replace(trial.material+'.M_HavenLocalReflection',material+'.M_HavenDockGlass')
    start = code.index('    Local.Reset(UMaterialInstanceDynamic::Create')
    end = code.index('\n }\n const bool Seat', start)
    code = code[:start] + '    Local.Reset(Mat);' + code[end:]
    code = code.replace('    if(Step==1){\n       Probe->CaptureScene();++Captures;\n    }','')
    start = code.index('    if(Step==1){',code.index(' if(!Pending){'))
    end = code.index('    auto* LP=',start)
    code = code[:start]+code[end:]
    assert 'Probe->' not in code and material in code
    return code.encode()


def validate(data):
    assert data['passed'] and not any(data[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
    metrics = data['presentationMetrics']
    assert metrics['restored'] and metrics['captures']==0
    rows = metrics['samples']
    assert [r['overlay'] for r in rows]==[False,True]*3 and all(r['stockGlass'] for r in rows)
    for a,b in zip(rows[::2],rows[1::2]):
        assert all(a[k]==b[k] for k in ('eye','rotation','fov','exposure','external'))


if __name__=='__main__':
    trial.observe_stop_request()
    out.mkdir(exist_ok=True)
    if sys.argv[1]=='build':
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build'
        flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl','WayfarerPackageAudit.cpp'},edit_source=edit,marker=trial.marker)
    else:
        assert sys.argv[1]=='capture'
        probe.capture(out,trial.normal,identity,validate,'MAIN657 baked station',bundle=assets/'bundle',
                      seed=seed,height=int(sys.argv[2]))
