"""MAIN495 frozen delivery identity and independent raw-FBX boundary review."""
import hashlib, importlib.util, json, re, sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
ROOT = L.parent
ART = ROOT / 'Starship-Interior/artifacts/gameplay-art'
E = L / 'Automation/Evidence/Review496'
W = ART / 'ART-WORLD-06-industrial-port-v1'
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2)+'\n').encode('utf8'))
def main():
    handoff = read(W / 'handoff-main495.json')
    packages=[]
    for item in handoff['items']:
        p=ROOT/item['package']['path']; sums=p/'SHA256SUMS.txt'
        assert sha(sums)==item['package']['sha256sums'], str(sums)
        rows={}
        for line in sums.read_text('utf-8-sig').splitlines():
            m=re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)',line); assert m,line
            name=m[2].replace('\\','/'); q=p/name
            assert '..' not in Path(name).parts and q.resolve().is_relative_to(p.resolve())
            assert name not in rows and sha(q)==m[1].lower(),name
            rows[name]=m[1].lower()
        actual={q.relative_to(p).as_posix() for q in p.rglob('*') if q.is_file()}
        assert actual==set(rows)|{'SHA256SUMS.txt'}
        assert len(actual)==item['package']['files']
        packages.append(dict(id=item['id'],path=str(p),sha256sums=sha(sums),files=len(actual),passed=True))
    p=W/'candidate-exterior-p0/source/k6_fbxio.py'
    spec=importlib.util.spec_from_file_location('raw496',p); raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
    differences=[]
    for name,row in handoff['items'][1]['sourceToCandidate'].items():
        a=ROOT/row['source'];b=W/'candidate-exterior-p0'/row['candidate']
        assert sha(a)==row['sourceSha256'] and sha(b)==row['sha256']
        aa=dict(raw.walk(raw.read(a)['top']));bb=dict(raw.walk(raw.read(b)['top']))
        assert aa.keys()==bb.keys()
        changed=[k for k in aa if aa[k].props!=bb[k].props]
        assert sorted(k.rsplit('/',1)[-1] for k in changed)==sorted(['UV[0]','UVIndex[0]','Tangents[0]','Binormals[0]']),changed
        differences.append(dict(mesh=name,unchangedNodes=len(aa)-len(changed),changed=changed))
    counts=[]
    for package in (W/'props-p0', W/'interior-proposal-p0', ART/'ART-MODULE-02-jump-core-v1/candidate-preview-p0'):
        for f in sorted((package/'fbx').glob('*.fbx')):
            d=raw.read(f); objects=next(n for n in d['top'] if n.name=='Objects')
            meshes=[n for n in objects.kids if n.name=='Geometry']
            faces=[]; vertices=[]
            for mesh in meshes:
                faces.extend(raw.value(mesh.one('PolygonVertexIndex').props[0]).tolist())
                vertices.extend(raw.value(mesh.one('Vertices').props[0]).reshape(-1,3).tolist())
            ends=[i for i,v in enumerate(faces) if v<0]
            sizes=[n-(ends[k-1] if k else -1) for k,n in enumerate(ends)]
            assert ends and ends[-1]==len(faces)-1 and all(n>=3 for n in sizes)
            assert len(meshes)==1 and vertices
            counts.append(dict(file=str(f),triangles=sum(n-2 for n in sizes),boundsRawCm=[[min(v[a] for v in vertices) for a in range(3)],[max(v[a] for v in vertices) for a in range(3)]],uvLayers=len(meshes[0].find('LayerElementUV')),slots=len([n for n in objects.kids if n.name=='Material'])))
    assert sum(r['triangles'] for r in counts if 'props-p0' in r['file'] and 'LOD0' in r['file'])<=6000
    assert sum(r['triangles'] for r in counts if 'props-p0' in r['file'] and 'LOD1' in r['file'])<=3000
    assert sum(r['triangles'] for r in counts if 'props-p0' in r['file'] and 'LOD2' in r['file'])<=1200
    assert all(r['uvLayers']==2 and r['slots']<=3 for r in counts)
    assert next(r for r in counts if 'SM_JumpCore' in r['file'])['triangles']==1932
    report=dict(task='MAIN496',passed=True,packages=packages,exteriorRawDiff=differences,meshes=counts,scope='Frozen identities, raw geometry/slot/UV boundaries and budgets; not native import, collision traversal or GPU acceptance.',installed=False,gpuVerified=False)
    write(E/'cpu-deliveries.json',report)
    print(json.dumps(dict(packages=packages,geometryFiles=len(counts),exteriorVariants=len(differences)),ensure_ascii=False))
if __name__=='__main__': main()
