"""New risks only: frozen identity, FBX edit whitelist, UV/material sampling."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.dont_write_bytecode=True
from diagnose import L,E,A,read,write,sha,ref,module

P=A/'ART-K01-01-exterior-refinement-v1/candidate-drive-material-p3'
O=E/'drive-material'

def main():
    hand=read(P.parent/'handoff-main577-drive-material.json')
    assert sha(P/'SHA256SUMS.txt')==hand['deliver']['sha256sums']=='04550008b0018b6bcd28807a8b1df97e89e7ec40bab1e02cc0d787580d3e179a'
    files={}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,name=line.split(maxsplit=1);name=name.lstrip('*')
        path=(P/name).resolve();assert path.is_relative_to(P.resolve()) and sha(path)==h
        files[name]=h
    assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
    assert len(files)+1==29
    binding=read(P/'binding.json');contract=L/'Docs/ArtContracts/ART-K01-01-drive-material-main577.json'
    assert sha(contract)==binding['contract']['sha256']
    manifest=read(P/'manifest.json')
    assert all(manifest[k] is False for k in ('installed','unrealVerified','gpuVerified'))
    f=module('driveFbx577',P/'source/k6_fbxio.py')
    source=f.read(L/'SourceData/FBX/batch_013.fbx')
    objects=next(n for n in source['top'] if n.name=='Objects')
    whitelist={('LayerElementUV','UVMap','UV'),('LayerElementUV','UVMap','UVIndex'),
        ('LayerElementTangent','UVMap','Tangents'),('LayerElementBinormal','UVMap','Binormals')}
    def compare(a,b,path=(),layer=None,changes=None):
        assert a.name==b.name and len(a.kids)==len(b.kids),(path,a.name,b.name)
        if a.name.startswith('LayerElement'):
            names=a.find('Name')
            layer=(a.name,f.value(names[0].props[0]).decode() if names else '')
        if a.props!=b.props:
            key=(*layer,a.name) if layer else ('', '', a.name)
            assert key in whitelist,(path,key)
            changes.append('.'.join(key))
        for x,y in zip(a.kids,b.kids):compare(x,y,path+(a.name,),layer,changes)
    reports={}
    for pid,entry in binding['parts'].items():
        assert sha(L/'SourceData/FBX/batch_013.fbx')==entry['sourceBatch']['sha256']
        candidate=f.read(P/entry['fbx']);obj=next(n for n in candidate['top'] if n.name=='Objects')
        assert sorted(n.name for n in obj.kids)==['Geometry','Material','Material','Material','Model']
        changes=[]
        for child in obj.kids:
            old=next(n for n in objects.kids if n.props[0]==child.props[0])
            compare(old,child,changes=changes)
        assert len(changes)==4
        g=obj.one('Geometry');arr=lambda n:f.value(n.props[0])
        indices=arr(g.one('PolygonVertexIndex')).copy();indices[indices<0]=-indices[indices<0]-1
        pos=arr(g.one('Vertices')).reshape(-1,3)[indices].reshape(-1,3,3)
        normals=g.one('LayerElementNormal');norm=arr(normals.one('Normals')).reshape(-1,3)[arr(normals.one('NormalsIndex'))].reshape(-1,3,3)
        uv=g.find('LayerElementUV')[0];uv0=arr(uv.one('UV')).reshape(-1,2)[arr(uv.one('UVIndex'))].reshape(-1,3,2)
        mats=arr(g.one('LayerElementMaterial').one('Materials'))
        assert pos.shape==(1728,3,3) and np.isfinite(uv0).all()
        assert np.bincount(mats).tolist()==[360,1080,288]
        rows=(1-uv0[:,:,1])*1024
        allowed=((rows>=32.49)&(rows<=287.51))|((rows>=384.49)&(rows<=639.51))|((rows>=736.49)&(rows<=991.51))
        assert allowed.all()
        band=np.select([rows<320,rows<672],[0,1],default=2)
        assert np.all(band[:,0,None]==band)
        assert np.all(band[mats==0]==0) and np.all(band[mats==2]==2)
        O.mkdir(exist_ok=True)
        np.savez(O/(pid+'-expected.npz'),positions=pos,normals=norm,uv0=uv0,materials=mats)
        reports[pid]=dict(changedOnly=changes,triangles=1728,geometryNormalsUV1NodeAndSlotsExact=True,
            uvTrianglesStayWithinOneBand=True,bandFaceCounts=np.bincount(band[:,0]).tolist())
    textures={}
    for name,t in binding['textures'].items():
        with Image.open(P/t['file']) as im:
            assert im.size==(1024,1024) and im.mode=='RGB'
            px=np.asarray(im);assert np.all(px==px[:,0:1,:])
            if name.endswith('ORM'):assert np.all(px[:,:,0]==255)
            textures[name]=dict(size=list(im.size),sha256=sha(P/t['file']),min=px.reshape(-1,3).min(0).tolist(),max=px.reshape(-1,3).max(0).tolist())
    write(O/'cpu.json',dict(passed=True,package=ref(P/'SHA256SUMS.txt'),files=files,contract=ref(contract),
        parts=reports,textures=textures,installed=False,unrealVerified=False,gpuVerified=False,
        caveat='Author CPU baseline omits native mat_0243 texture response; visual benefit requires ordinary native comparison. No rerender or third author attempt.'))
    print(dict(files=len(files)+1,parts=reports,passed=True))

if __name__=='__main__':main()
