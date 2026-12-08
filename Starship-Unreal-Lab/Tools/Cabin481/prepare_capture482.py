from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin482/visual'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
assert read(E.parent/'runtime/native-current.json')['passed']
b=read(T/'fixtures-candidate/bindings.json')
for r in b['scene']['meshes']:
 if r['id'] in ('SM_C03_Deck','SM_C03_Interior','SM_C03_Cooling_A','SM_C03_Cooling_B'):r['path']='/Game/Wayfarer/Inspection472/C03Interior/Meshes/'+r['id']+'.'+r['id']
write(T/'fixtures-candidate/gpu-bindings.json',b)
s=(T/'capture.py').read_text('utf8')
s=s.replace("Automation/Evidence/Cabin481/visual-r1","Automation/Evidence/Cabin482/visual")
s=s.replace("['aisle-before','aisle-after','cockpit-before','cockpit-after']","['fixtures-aisle','fixtures-helm','doors-before','doors-after']")
s=s.replace('Tools/Cabin481/interior.inl','Tools/Cabin481/fixtures-visual482.inl').replace('Tools/Cabin481/overlay.json','Tools/Cabin481/fixtures-overlay.json')
s=s.replace('Tools/Cabin481/candidate','Tools/Cabin481/fixtures-candidate').replace("OUT.parent/'native-current.json'","OUT.parent/'runtime/native-current.json'")
s=s.replace('Tools/Cabin481/fixtures-candidate/bindings.json','Tools/Cabin481/fixtures-candidate/gpu-bindings.json')
s=s.replace("nativeSHA256=sha(Path(native_result['folder'])/'native.json'))","nativeSHA256=sha(Path(native_result['folder'])/'native.json'),extraContainerSHA256=sha(OUT.parent/'compare/bundle/manifest.json'))")
a=s.index('    for i in (0,2):');b0=s.index('    assert all(sha(result/n)',a)
s=s[:a]+'''    assert len(p['fixtures'])==9 and len(p['lights'])==10 and p['wearMeshCount']==3 and p['meshSwaps']==0
    before,after=p['samples'][2:4]
    assert not before['wearCandidate'] and after['wearCandidate']
    for key in ('exposure','camera','rotation','fov','state'):assert before[key]==after[key]
'''+s[b0:]
anchor="        fixture = clone/";at=s.index(anchor)
s=s[:at]+'''        import bundle482
        extra=read(OUT.parent/'compare/bundle/manifest.json')
        assert extra['testOnly'] and not extra['installed']
        bundle482.identity(bundle482.DIGEST)
        for file,digest in extra['files'].items():
            p=Path(file);assert p.parent.resolve()==(OUT.parent/'compare/bundle').resolve() and sha(p)==digest
            assert p.name in {'Cabin482.utoc','Cabin482.ucas','Cabin482_P.pak'}
            dest=clone/'WayfarerCandidate/Content/Paks'/p.name.replace('Cabin482_P.pak','Cabin482.pak')
            assert not dest.exists();shutil.copy2(p,dest)
        state['extraAssetContainers']=extra['files']
'''+s[at:]
(T/'capture482.py').write_bytes(s.encode())
p=read(L/'Automation/Evidence/Cabin481/visual-r2/comparison.json')
p.update(fixtureSha256=sha(T/'fixtures-visual482.inl'),frames=[dict(name=n) for n in ('fixtures-aisle','fixtures-helm','doors-before','doors-after')],
 reason='Only nine new fixtures and P7-r1 BC/ORM; reuse completed P8+P11 dual-resolution material/light views.')
write(E/'comparison.json',p)
s=(T/'visual.py').read_text('utf8').replace('import capture as c','import capture482 as c')
(T/'visual482.py').write_bytes(s.encode())
print('Four bounded new views per resolution; previous P8 cameras not repeated.')
