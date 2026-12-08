"""MAIN503: verify only the six changed FBX, reuse immutable geometry evidence."""
import importlib.util,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,W,ROOT
E=L/'Automation/Evidence/Review504';P=W/'candidate-equipment-material-p0'

def main():
    assert sha(P/'SHA256SUMS.txt')=='6aba4b717f934211faa1b41e50ef8d143b2313288b8a4631ad90d8bd828bc75e'
    entries={}
    for line in (P/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})\s+\*?(.+)',line);assert m
        n=m[2].replace('\\','/');q=P/n
        assert q.resolve().is_relative_to(P.resolve()) and sha(q)==m[1];entries[n]=m[1]
    assert {q.relative_to(P).as_posix() for q in P.rglob('*') if q.is_file()}==set(entries)|{'SHA256SUMS.txt'}
    spec=importlib.util.spec_from_file_location('fbx504',W/'candidate-exterior-p0/source/k6_fbxio.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
    b=read(P/'data/bindings.json');rows=[]
    for name,r in b['pieces'].items():
        assert [x['material'] for x in r['slots']]==['MI_W06_Industrial_Hull','MI_W06_Industrial_Frame','MI_W06_Industrial_Hull']
        for lod,item in r['lods'].items():
            a=ROOT/item['source'];z=P/item['fbx'];assert sha(a)==item['sourceSha256'] and sha(z)==item['sha256']
            aa=dict(f.walk(f.read(a)['top']));bb=dict(f.walk(f.read(z)['top']));assert aa.keys()==bb.keys()
            changed=[k for k in aa if aa[k].props!=bb[k].props]
            assert sorted(k.rsplit('/',1)[-1] for k in changed)==sorted(['UV[0]','UVIndex[0]','Tangents[0]','Binormals[0]']),changed
            assert all('/LayerElementUV[0]/' in k or '/LayerElementTangent[0]/' in k or '/LayerElementBinormal[0]/' in k for k in changed),changed
            rows.append(dict(mesh=name,lod=int(lod),changed=changed))
    assert len(rows)==6 and b['newTextures']==b['newInstances']==0
    write(E/'cpu.json',dict(passed=True,files=len(entries)+1,sha256sums=sha(P/'SHA256SUMS.txt'),meshes=rows,
        frozenUnchanged=True,scope='Identity, UV0/tangent-only boundary, shared binding and zero new textures. Author post-hoc contrast thresholds are not acceptance criteria.',installed=False,gpuVerified=False))
    print('MAIN503 hash and six UV-only FBX passed:',len(entries)+1,'files')
if __name__=='__main__':main()
