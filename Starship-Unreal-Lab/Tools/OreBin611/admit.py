"""Independent scope and shape admission of the sealed-bin roof."""
from pathlib import Path
import sys
import numpy as np

L=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(L/'Tools/Outer561'))
import review as fbx
read,sha,write=fbx.read,fbx.sha,fbx.write
E=L/'Automation/Evidence/OreBin611'
CONTRACT=L/'Docs/ArtContracts/ART-WORLD-11-ore-bin-roof-main611.json'


def main():
    c=read(CONTRACT)
    package=Path(c['deliver']['folder'])
    handoff=package.parent/'handoff-main611-ore-bin-roof.json'
    delivery=read(handoff)['deliver']
    sums=package/'SHA256SUMS.txt'
    assert sha(CONTRACT).startswith(read(handoff)['contract']['sha256Prefix'])
    assert sha(sums)==delivery['sha256sums']=='fdae6919827c03fff28cd3f0caaa88acae4243fd3b7753d0f2f18fc2ea0be69c'
    files={}
    for line in sums.read_text('utf-8-sig').splitlines():
        h,n=line.split(maxsplit=1)
        path=(package/n.lstrip('*')).resolve()
        assert path.is_relative_to(package.resolve()) and path not in files and sha(path)==h
        files[path]=h
    assert set(files)|{sums}=={p for p in package.rglob('*') if p.is_file()}
    for item in [c[k] for k in ('visual','query','assembly','baseline')]+[r['native'] for r in c['materials']]:
        assert sha(Path(item['path']))==item['sha256']
    src=package/delivery['fbx']['path']
    assert sha(src)==delivery['fbx']['sha256']
    a,b=(fbx.unpack(p) for p in [Path(c['baseline']['path']),src])
    bind=read(package/'data/binding.json')
    assert [m['material'] for m in c['materials']]==[m['material'] for m in bind['slots']]
    assert a['names']==b['names']==[m['slot'] for m in c['materials']]
    assert fbx.fp(a['model'])==fbx.fp(b['model'])
    assert [fbx.fp(m) for m in a['materials']]==[fbx.fp(m) for m in b['materials']]
    rt=c['geometry']['allowedFaces0Based']
    keep=sorted(set(range(len(a['tris'])))-set(rt))
    assert len(keep)==220 and len(b['tris'])==800
    for k in ('tris','normals','uv','slots'):
        assert np.array_equal(a[k][keep],b[k][keep]),k
    def corners(g,layer,key):
        node=g.one(layer)
        assert fbx.k.value(node.one('MappingInformationType').props[0])==b'ByPolygonVertex'
        values=fbx.arr(node,key).reshape(-1,3)
        key_index=key+'Index'
        if node.find(key_index):values=values[fbx.arr(node,key_index)]
        return values.reshape(-1,3,3)
    for layer,key in [('LayerElementTangent','Tangents'),('LayerElementBinormal','Binormals')]:
        assert np.array_equal(corners(a['g'],layer,key)[keep],corners(b['g'],layer,key)[keep]),key
    assert np.array_equal(fbx.arr(a['g'].one('LayerElementSmoothing'),'Smoothing')[keep],
                          fbx.arr(b['g'].one('LayerElementSmoothing'),'Smoothing')[keep])
    roof=a['tris'][rt]
    points=b['tris'][rt+list(range(len(a['tris']),len(b['tris'])))].reshape(-1,3)
    normals=np.cross(roof[:,1]-roof[:,0],roof[:,2]-roof[:,0])
    normals*=np.sign(normals[:,2,None])
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    outside=np.max(np.sum((points[:,None,:]-roof[None,:,0,:])*normals,axis=2))
    assert outside<.001 and points[:,2].min()>=roof[:,:,2].min()-.001
    assert set(map(tuple,roof.reshape(-1,3)))<=set(map(tuple,points))
    assert np.array_equal([a['vertices'].min(0),a['vertices'].max(0)],[b['vertices'].min(0),b['vertices'].max(0)])
    uv=b['uv'].copy()
    uv[:,:,1]=1-uv[:,:,1]
    np.savez_compressed(E/'native-expected.npz',triangles=b['tris']*[1,-1,1],uv=uv,normals=b['normals']*[1,-1,1],slots=b['slots'])
    result=dict(passed=True,package=str(package),packageSHA=sha(sums),filesIncludingManifest=len(files)+1,
                fbx=str(src),sha256=sha(src),slots=b['names'],materials=[m['material'] for m in bind['slots']],
                protected=len(keep),old=len(a['tris']),new=len(b['tris']),roofHalfspaceExcessCm=float(outside),
                instanceRows=bind['rows'],oldVisual=c['visual'],oldQuery=c['query'],
                cpuReview='The seat ring, raised lid and asymmetrical hinge are distinct on /011 in both original-size colour and neutral geometry views. /012 is cropped; no secondary hatch visibility claim.',
                installed=False,unrealVerified=False,gpuVerified=False)
    write(E/'admission.json',result)
    print({k:result[k] for k in ('filesIncludingManifest','protected','new','roofHalfspaceExcessCm')})


if __name__=='__main__':main()
