"""Non-emissive coating on strut casings and shoe tops only. Chrome rods stay exposed."""
import sys
from gear686 import L,Path,read,ref,write,flight_audit,probe,normal,seed,observer
out=L/'Automation/Evidence/Gear686/passive'
surface=L/'SourceData/import-manifest.json'


def identity():
    materials={m['id']:m for m in read(surface)['materials']}
    published=read(normal)
    toc=next(Path(published['root']).rglob('WayfarerCandidate-Windows.utoc'))
    directory=toc.read_bytes().lower()
    for name in ('mat_0004','mat_0028'):
        spec=materials[name]
        assert all(spec['emission'][ch]==0 for ch in 'rgb') and spec['metallic']==0
        assert ('mi_'+name+'.uasset').encode() in directory
    return {k:ref(v) for k,v in dict(normal=normal,seed=seed,baseObserver=observer,
        driver=Path(__file__),surface=surface).items()}


def edit(name,raw):
    code=observer.read_text(encoding='utf8')
    code=code.replace('MI_mat_0015','MI_mat_0004').replace('static int Step','static UMaterialInterface* Shoe=nullptr;\n static int Step')
    needle='if(!Paint||Parts.Num()'
    assert code.count(needle)==1
    code=code.replace(needle,'Shoe=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Wayfarer/Materials/Instances/MI_mat_0028.MI_mat_0028"));\n   if(!Paint||!Shoe||Parts.Num()')
    needle='Parts[I]->SetMaterial(0,Step==1?Paint:Original[I]);'
    assert code.count(needle)==1
    return code.replace(needle,'''{
   auto* Next=Original[I];
   const FString Mat=Next->GetName();
   if(Step==1 && Mat==TEXT("MI_mat_0226"))Next=Paint;
   if(Step==1 && Mat==TEXT("MI_mat_0227"))Next=Shoe;
   Parts[I]->SetMaterial(0,Next);
 }''').encode()


def validate(result):
    assert result['passed'] and not any(result[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
    stock,finish,restored=result['presentationMetrics']['samples']
    assert stock['bindings']==restored['bindings'] and len(stock['bindings'])==8
    expected={'MI_mat_0226':'MI_mat_0004','MI_mat_0227':'MI_mat_0028','MI_mat_0225':'MI_mat_0225'}
    for a,b in zip(stock['bindings'],finish['bindings']):
        assert a['mesh']==b['mesh'] and a['centre']==b['centre']
        assert a['material']==a['original'] and b['material']==expected[a['material']]
    assert sum(a['material']!=b['material'] for a,b in zip(stock['bindings'],finish['bindings']))==6
    for key in ('eye','rot','fov','exposure'):
        assert stock[key]==finish[key]==restored[key]


if __name__=='__main__':
    if sys.argv[1]=='build':
        out.mkdir(exist_ok=True)
        write(out/'inputs.json',identity())
        flight_audit.OUT=out/'build';flight_audit.OUT.mkdir(exist_ok=True)
        flight_audit.build(prepare=identity,audit=L/probe.SOURCE/'Private/WayfarerPatch323Audit.inl',
            edit_names={'WayfarerConsole603Audit.inl'},edit_source=edit,marker='Haven gear686 finish')
    elif sys.argv[1] in ('720','1080'):
        probe.capture(out,normal,identity,validate,'MAIN686 passive finish',seed=seed,height=int(sys.argv[1]))
