"""Verify only the new 160-face UV/material scope against the corrected r8 FBX."""
import sys
import numpy as np
from PIL import Image
sys.dont_write_bytecode=True
from diagnose import L,E,A,read,write,sha,ref,module
P=A/'ART-K01-01-exterior-refinement-v1/candidate-stern-surface-p4';O=E/'stern-surface'

def main():
    assert sha(P/'SHA256SUMS.txt')=='671c95c27a69612a805e95a710642097a95a98801a542dc462c482ed0c3cb35e'
    files={}
    for line in (P/'SHA256SUMS.txt').read_text('utf8').splitlines():
        digest,name=line.split(maxsplit=1);name=name.lstrip('*');path=(P/name).resolve()
        assert path.is_relative_to(P.resolve()) and sha(path)==digest;files[name]=digest
    assert {p.relative_to(P).as_posix() for p in P.rglob('*') if p.is_file()}==set(files)|{'SHA256SUMS.txt'}
    assert len(files)+1==27
    b=read(P/'binding.json');contract=L/'Docs/ArtContracts/ART-K01-01-stern-surface-main577.json'
    assert sha(contract)==b['contract']['sha256']
    src=E/'large-panels/corrected/part_02484.fbx';assert sha(src)==b['source']['sha256']
    f=module('sternFbx577',P/'source/k6_fbxio.py');arr=lambda n:f.value(n.props[0])
    old=f.read(src);new=f.read(P/b['fbx'])
    oo=next(n for n in old['top'] if n.name=='Objects');no=next(n for n in new['top'] if n.name=='Objects')
    allowed={('LayerElementUV','UVMap','UV'),('LayerElementUV','UVMap','UVIndex'),
        ('LayerElementTangent','UVMap','Tangents'),('LayerElementBinormal','UVMap','Binormals'),('LayerElementMaterial','','Materials')}
    changed=[]
    def compare(a,c,layer=None):
        assert a.name==c.name and len(a.kids)==len(c.kids)
        if a.name.startswith('LayerElement'):
            names=a.find('Name');layer=(a.name,f.value(names[0].props[0]).decode() if names else '')
        if a.props!=c.props:
            key=(*layer,a.name) if layer else ('','',a.name)
            assert key in allowed,key;changed.append(key)
        for x,y in zip(a.kids,c.kids):compare(x,y,layer)
    for n in oo.kids:
        match=[c for c in no.kids if c.props[0]==n.props[0]];assert len(match)==1;compare(n,match[0])
    assert len(no.kids)==len(oo.kids)+1 and set(changed)==allowed
    g0=oo.one('Geometry');g=no.one('Geometry');fs=np.arange(2006,2166);cs=(fs[:,None]*3+np.arange(3)).ravel()
    keep=np.ones(7443*3,dtype=bool);keep[cs]=False
    def layer(n,kind):return next(c for c in n.find(kind) if f.value(c.one('Name').props[0])==b'UVMap')
    u0,u1=layer(g0,'LayerElementUV'),layer(g,'LayerElementUV')
    uv0=arr(u0.one('UV')).reshape(-1,2);uv1=arr(u1.one('UV')).reshape(-1,2)
    ix0,ix1=arr(u0.one('UVIndex')),arr(u1.one('UVIndex'))
    assert np.array_equal(uv0,uv1[:len(uv0)]) and np.array_equal(ix0[keep],ix1[keep])
    for kind,name in [('LayerElementTangent','Tangents'),('LayerElementBinormal','Binormals')]:
        assert np.array_equal(arr(layer(g0,kind).one(name)).reshape(-1,3)[keep],arr(layer(g,kind).one(name)).reshape(-1,3)[keep])
    m0=arr(g0.one('LayerElementMaterial').one('Materials'));m1=arr(g.one('LayerElementMaterial').one('Materials'))
    assert np.array_equal(np.flatnonzero(m0!=m1),fs) and np.all(m0[fs]==0) and np.all(m1[fs]==5)
    names=[f.value(n.props[1]).split(b'\0')[0].decode() for n in no.kids if n.name=='Material']
    assert names==[s['slot'] for s in b['slots']]
    idx=arr(g.one('PolygonVertexIndex')).copy();assert len(idx)==7443*3 and np.all(idx[2::3]<0)
    idx[idx<0]=-idx[idx<0]-1
    pos=arr(g.one('Vertices')).reshape(-1,3)[idx].reshape(-1,3,3)
    n=g.one('LayerElementNormal');norm=arr(n.one('Normals')).reshape(-1,3)[arr(n.one('NormalsIndex'))].reshape(-1,3,3)
    uv=uv1[ix1].reshape(-1,3,2);assert np.isfinite(uv).all()
    assert np.all((uv[fs]>=0)&(uv[fs]<=1))
    textures={}
    for name,row in b['textures'].items():
        assert sha(P/row['file'])==row['sha256']
        with Image.open(P/row['file']) as im:
            assert im.size==(1024,1024) and im.mode=='RGB';px=np.asarray(im)
            if name.endswith('_ORM'):assert np.all(px[:,:,0]==255) and np.all(px[:,:,2]==0)
            textures[name]=dict(**ref(P/row['file']),size=[1024,1024])
    O.mkdir(exist_ok=True)
    np.savez(O/'expected.npz',positions=pos,normals=norm,uv0=uv,materials=m1)
    write(O/'cpu.json',dict(passed=True,package=ref(P/'SHA256SUMS.txt'),files=files,source=ref(src),candidate=ref(P/b['fbx']),
        contract=ref(contract),triangles=7443,selectedTriangles=160,slots=names,changes=changed,textures=textures,
        geometryNormalsUV1AndUnselectedCornersExact=True,installed=False,unrealVerified=False,gpuVerified=False,
        caveat='CPU lighting differs from the client. No normal-view gain claimed before ordinary paired capture.'))
    print(dict(passed=True,files=27,triangles=7443,changedFaces=160))

if __name__=='__main__':main()
