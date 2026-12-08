"""One-time specialization of the existing fixed isolated runner, no engine launch."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
for name in ['assets.py','native.py','bundle.py','compare.py','compare.inl.template','capture.py']:
    p=HERE/name
    if p.exists():raise RuntimeError('Existing tool retained: '+name)
    s=(HERE.parent/'Exterior415'/name).read_text('utf-8')
    s=s.replace('Exterior415','Exterior417').replace('MAIN415','MAIN417').replace('Exterior412','Exterior417')
    if name=='assets.py':s=s.replace('total==3990','total==6979').replace('Frozen two-part triangle count differs','Frozen hull triangle count differs')
    if name=='native.py':
        s=s.replace("deps=a.PLAN['reusedNativeFiles']","deps=read(OUT/'cpu.json')['reusedNativeFiles']")
        s=s.replace("len(deps)==4,'Exactly four existing material dependencies expected'","len(deps)==11,'Eleven existing material dependencies expected'")
        s=s.replace("len(files)==5,'Exactly five new native assets required'","len(files)==4,'Exactly four new native assets required'")
    if name=='compare.py':
        s=s.replace('baselineVersion=411','baselineVersion=416')
        s=s.replace("original = approved[pid]['nativeObjectPath']","original = '/Game/Exterior408/Meshes/batch_013_part_02484.batch_013_part_02484'")
        s=s.replace('MI_K01StarboardShoulder','MI_K01StarboardHullFore')
    if name=='compare.inl.template':
        s=s.replace('FName(TEXT("mat_k01port"))','FName(TEXT("mat_k01starboardhull"))')
        old='(M->GetName()==TEXT("batch_013_part_02488")?TEXT("/Game/Exterior417/Materials/MI_K01StarboardShoulder.MI_K01StarboardShoulder"):TEXT("/Game/Exterior408/Materials/MI_K01Port.MI_K01Port"))'
        assert old in s
        s=s.replace(old,'TEXT("/Game/Exterior417/Materials/MI_K01StarboardHullFore.MI_K01StarboardHullFore")')
    if name=='capture.py':
        s=s.replace('Exterior411/normal-r1/static.json','Exterior416/normal/static.json')
        s=s.replace('e5caf3e94a318e51c6dadc69900449da3a7e11a09816845030ffbbe4d3cc9341','fcc80b0cce61e78ae326758b5fbad9f35dbda40d0bd2a8c866236e8e2091326d')
        s=s.replace('Wayfarer-Playable-411','Wayfarer-Playable-416').replace("static['version']==411","static['version']==416").replace("p['baselineVersion']==411","p['baselineVersion']==416").replace('version=411','version=416')
    p.write_text(s,'utf-8')
print('Fixed MAIN417 adapters prepared; no engine or production asset touched.')
