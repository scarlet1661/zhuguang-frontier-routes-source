"""Check the installed front pane against the actual sign at the predicted ordinary orbit."""
import sys
from pathlib import Path
from canopy_source656 import flight_audit, L, normal, out, probe, read, ref, seed, template, write
from canopy_probe656 import xyz

job = out / 'sign'
marker = 'canopy656 reflected sign'


def identity():
    return dict(ordinary=ref(normal), orbit=ref(out/'next-orbit.json'), template=ref(template),
                runner=ref(Path(__file__)), seed=ref(seed), task='MAIN656 sign', testOnly=True)


def observer(name, raw):
    cam = read(out/'next-orbit.json')['best']
    code = template.read_text('utf-8')
    start = code.index('  for(TActorIterator<AActor>')
    end = code.index('  Loaded=Clone',start)
    code = code[:start]+'''  for(TActorIterator<AWayfarerWorld> It(R.GetWorld());It;++It){
    TArray<UPrimitiveComponent*> Components;It->GetComponents(Components);
    for(auto* M:Components)if(M->ComponentHasTag(FName(TEXT("text_wpart_00624")))){
       if(Wall)return End(false);
       Wall=M;
    }
  }
  if(!Wall||!Wall->IsVisible()||!Wall->GetComponentLocation().Equals(FVector(900,-2380,700),.2))return End(false);
'''+code[end:]
    coords = lambda k: ','.join(f'{v:.9f}' for v in xyz(cam[k]))
    edits = {'UStaticMeshComponent* Wall':'UPrimitiveComponent* Wall',
             'canopy642 reflected wall isolation':marker, '1338.408126,2170.132335,879.064':coords('eye'),
             '-16.435337,-123.825222,0':coords('rotation'),'Wall->GetStaticMesh()->GetPathName()':'Wall->GetPathName()',
             '"wall"':'"sign"', '"wallLocation"':'"signLocation"',
             '"wall-present.png"':'"sign-present.png"', '"wall-absent.png"':'"sign-absent.png"',
             '"wall-restored.png"':'"sign-restored.png"'}
    for old,new in edits.items():
        assert code.count(old)==1, old
        code=code.replace(old,new)
    return code.encode()


def validate(data):
    m=data['presentationMetrics']
    assert data['passed'] and not any(data[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
    rows=m['samples']
    assert m['restored'] and [r['visible'] for r in rows]==[True,False,True]
    assert all(all(row[k]==rows[0][k] for k in ('eye','rotation','exposure','fov','signLocation')) for row in rows)


if __name__=='__main__':
    assert not (L/'Automation/stop-shipping-acceptance').exists()
    if sys.argv[1]=='build':
        flight_audit.OUT=job/'build'
        flight_audit.OUT.mkdir(exist_ok=True,parents=True)
        write(job/'inputs.json',identity())
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
                           edit_names={'WayfarerConsole603Audit.inl'},edit_source=observer,marker=marker)
    elif sys.argv[1]=='capture':
        probe.capture(job,normal,identity,validate,'MAIN656 sign',seed=seed,height=720)
    else:
        raise ValueError('build | capture')
