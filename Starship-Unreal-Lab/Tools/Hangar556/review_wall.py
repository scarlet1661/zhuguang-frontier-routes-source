"""Read-only review of the 18 frozen wall candidates against the source contract."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
P = L.parent / 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-08-haven-hangar-v1/candidate-wall-p0'
E = L / 'Automation/Evidence/Hangar556'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return json.loads(p.read_bytes())
def write(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2)+'\n').encode())

def main():
    files = {}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h, n = line.split(None, 1); n = n.lstrip('*')
        p = (P/n).resolve(); assert p.is_relative_to(P.resolve()) and p.is_file()
        assert n not in files and sha(p) == h, n
        files[n] = h
    assert set(files) == {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}-{'SHA256SUMS.txt'}
    cpath = L/'Docs/ArtContracts/ART-WORLD-08-haven-hangar-main556.json'
    c, b, manifest = read(cpath), read(P/'binding.json'), read(P/'manifest.json')
    assert b['contract']['sha256'] == manifest['contract']['sha256'] == sha(cpath)
    assert all(manifest[k] is False for k in ('installed','unrealVerified','gpuVerified'))
    assert {x['part'] for x in b['parts']} == {x['id'] for x in c['main']['parts']}
    spec = importlib.util.spec_from_file_location('h8_fbx_readonly',P/'source/k6_fbxio.py')
    k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
    def objects(doc): return next(n for n in doc['top'] if n.name=='Objects')
    def name(n): return k.value(n.props[1]).split(b'\0')[0].decode()
    def array(n,key): return k.value(n.one(key).props[0])
    def fingerprint(n): return (n.name,tuple(n.props),tuple(fingerprint(x) for x in n.kids))
    def find(doc,typ,pid):
        rows=[x for x in objects(doc).kids if x.name==typ and name(x)==pid]
        assert len(rows)==1,(typ,pid,[name(x) for x in objects(doc).kids]);return rows[0]
    sources={}; rows=[]
    for item in c['main']['parts']:
        pid=item['id']; row=next(x for x in b['parts'] if x['part']==pid)
        for key in ('sourceFbx','nativeAsset'):
            assert sha(Path(item[key]['path']))==item[key]['sha256'],(pid,key)
        source=Path(item['sourceFbx']['path'])
        if source not in sources:sources[source]=k.read(source)
        old=sources[source]; candidate=P/row['candidate']['fbx']
        assert sha(candidate)==row['candidate']['sha256']
        new=k.read(candidate)
        oldm,newm=find(old,'Model',pid),find(new,'Model',pid)
        assert fingerprint(oldm)==fingerprint(newm),(pid,'model transform or pivot changed')
        # Geometry is connected to its Model by numeric ID, not a guessed display name.
        def geo(doc,model):
            mid=k.value(model.props[0]); connections=next(n for n in doc['top'] if n.name=='Connections')
            ids={k.value(x.props[0]):x for x in objects(doc).kids}
            return next(ids[k.value(x.props[1])] for x in connections.kids
                        if k.value(x.props[2])==mid and ids.get(k.value(x.props[1])) is not None
                        and ids[k.value(x.props[1])].name=='Geometry')
        og,ng=geo(old,oldm),geo(new,newm)
        ov=array(og,'Vertices').reshape(-1,3); nv=array(ng,'Vertices').reshape(-1,3)
        assert np.isfinite(nv).all()
        lo,hi=ov.min(0),ov.max(0)
        # Source FBX uses metres; the contract bounds came through float32 UE cm.
        # 0.001 cm tolerates that representation only, not an altered silhouette.
        bound_error=float(max(np.max(np.abs(nv.min(0)-lo)),np.max(np.abs(nv.max(0)-hi))))*100
        assert np.max(np.maximum(lo-nv,nv-hi))*100<0.001,(pid,'outside original solid')
        assert bound_error<0.001,(pid,'bounds',bound_error)
        ix=array(ng,'PolygonVertexIndex');faces=[];f=[]
        for v in ix:
            f.append(int(v if v>=0 else -v-1))
            if v<0:faces.append(f);f=[]
        assert not f and all(len(x)>=3 for x in faces)
        triangles=sum(len(x)-2 for x in faces)
        assert triangles==row['candidate']['triangles']
        # Each source is a box; outward, nonzero-area convex faces retain a closed hull.
        edges={}; centre=(lo+hi)/2
        for face in faces:
            p=nv[face]; n=np.cross(p[1]-p[0],p[2]-p[0])
            assert np.linalg.norm(n)>1e-10,(pid,'degenerate face')
            assert np.dot(n,p.mean(0)-centre)>0,(pid,'inward winding')
            for a,z in zip(face,face[1:]+face[:1]):
                key=tuple(sorted((tuple(nv[a]),tuple(nv[z]))));edges[key]=edges.get(key,0)+1
        assert all(n==2 for n in edges.values()),(pid,'open/nonmanifold geometric edge')
        ouv,nuv=og.find('LayerElementUV'),ng.find('LayerElementUV')
        assert len(nuv)==len(ouv)==2
        assert [x.one('Name').props for x in nuv]==[x.one('Name').props for x in ouv]
        assert all(np.isfinite(array(x,'UV')).all() for x in nuv)
        mats=[x for x in objects(new).kids if x.name=='Material']
        assert [name(x) for x in mats]==item['slots']
        for mat in mats:assert fingerprint(mat)==fingerprint(find(old,'Material',name(mat)))
        rows.append(dict(id=pid,baseline=item['ueAsset'],baselineSHA=item['nativeAsset']['sha256'],
                         candidate='/Game/Wayfarer/Hangar556/Meshes/SM_W08_'+pid,
                         source=str(candidate),sourceSHA=sha(candidate),triangles=triangles,
                         oldTriangles=item['triangles'],slots=item['slots'],insideOriginalSolid=True,
                         unchangedModelAndSlots=True,closedOutwardFaces=True,uvChannels=2,boundsErrorCm=bound_error))
    assert sum(r['triangles']-r['oldTriangles'] for r in rows)<=2500
    textures=[]
    for param,n in b['materialInstance']['textures'].items():
        p=P/n
        with Image.open(p) as im:assert im.size==(2048,2048) and im.mode in ('RGB','RGBA')
        textures.append(dict(param=param,path=str(p),name=p.stem,sha256=sha(p)))
    result=dict(passed=True,package=str(P),packageSHA256=sha(P/'SHA256SUMS.txt'),fileCount=len(files)+1,
                contractSHA256=sha(cpath),parts=rows,trianglesBefore=sum(x['oldTriangles'] for x in rows),
                trianglesAfter=sum(x['triangles'] for x in rows),textures=textures,
                material=b['materialInstance']['name'],parent=b['materialInstance']['parent'],
                installed=False,gpuVerified=False,unrealVerified=False,
                visualReview='CPU preview: wall lower protection band and doorway read better; subtle at whole-ship view. Native lighting benefit pending.')
    write(E/'wall-review.json',result)
    print(json.dumps({k:result[k] for k in ('passed','packageSHA256','fileCount','trianglesBefore','trianglesAfter')},ensure_ascii=False))
if __name__=='__main__':main()
