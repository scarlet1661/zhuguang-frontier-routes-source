"""Form one shallow recessed bead in the existing 12-sided bin shell."""
from pathlib import Path
import sys

import numpy as np
from playable_study import lab, read, write, digest

sys.path.insert(0, str(lab/'Tools/Outer561'))
from review import unpack, arr, k

out = lab/'Automation/Evidence/Feeder711/bin-shell/bead'
# Local centimetres. Preserve both ends of the old side wall.
profile = [(520, 0), (2506, 0), (2513, 6), (2527, 6), (2534, 0), (2820, 0)]


def nearest_ladder_mount():
    evidence=lab/'Automation/Evidence'
    ref=read(evidence/'Access698/mine/input.json')['obj']
    obj=Path(ref['path'])
    assert digest(obj)==ref['sha256']
    release=read(evidence/'YardBoom701/normal-r2/packaged-world/review.json')['actual']
    table=Path(release['path'])
    assert digest(table)==release['sha256']
    row=next(r for r in read(table)['pieces'] if r['id']=='belt_mine/011')
    assert row['zAxisUe']==[0,0,1] and row['scale']==1
    low,high=[(row['locationUeCm'][2]+profile[i][0])/100 for i in (1,-2)]
    zs=[];gaps=[]
    for line in obj.read_text('ascii').splitlines():
        words=line.split()
        if not words:continue
        if words[0]=='v':zs.append(float(words[3]))
        if words[0]=='g':group=words[1]
        if words[0]=='f' and group=='girder':
            heights=[zs[int(w)-1] for w in words[1:]]
            gaps.append(max(low-max(heights),min(heights)-high,0))
    assert min(gaps)>0
    return dict(objSHA=ref['sha256'],group='girder',checkedFaces=len(gaps),siteHeightM=[low,high],verticalGapCm=min(gaps)*100)


def build():
    out.mkdir(parents=True, exist_ok=True)
    base = read(lab/'Automation/Evidence/OreBin611/admission.json')
    src = Path(base['fbx'])
    assert digest(src) == base['sha256']
    doc = k.read(src)
    geo = next(o for o in doc['top'] if o.name == 'Objects').one('Geometry')
    mesh = unpack(src)
    vertices = mesh['vertices'].tolist()
    face_ids = mesh['indices'].copy().tolist()
    layers = {}
    for name, field, indices, dims in [('Normal','Normals','NormalsIndex',3), ('UV','UV','UVIndex',2)]:
        node = geo.one('LayerElement'+name)
        layers[name] = [arr(node,field).reshape(-1,dims).tolist(), arr(node,indices).reshape(-1,3).tolist()]
    tangents, binormals = [arr(geo.one('LayerElement'+a),a+'s').reshape(-1,3,3).tolist() for a in ('Tangent','Binormal')]
    material = mesh['slots'].tolist()
    smoothing = arr(geo.one('LayerElementSmoothing'),'Smoothing').tolist()
    wall = np.flatnonzero(np.ptp(mesh['tris'][:,:,2],axis=1)==2300)
    assert len(wall)==24
    rings = {}
    for first,second in wall.reshape(-1,2):
        corners = [*face_ids[first], face_ids[second][-1]]
        assert face_ids[second][:2] == [corners[0],corners[2]]
        p = mesh['vertices'][corners]
        assert np.allclose(p[:,2],[520,520,2820,2820]) and np.allclose(p[:2,:2],p[[3,2],:2])
        uvs = np.vstack((mesh['uv'][first],mesh['uv'][second,-1]))
        norms = np.vstack((mesh['normals'][first],mesh['normals'][second,-1]))
        def ring_vertex(side,level):
            if level==0:return corners[side]
            if level==len(profile)-1:return corners[3-side]
            key=(corners[side],level)
            if key not in rings:
                z,depth=profile[level]
                radius=np.linalg.norm(p[side,:2])
                assert abs(radius-1000)<.001
                rings[key]=len(vertices)
                vertices.append([*(p[side,:2]*(1-depth/radius)),z])
            return rings[key]
        for level,((z0,d0),(z1,d1)) in enumerate(zip(profile,profile[1:])):
            quad=[ring_vertex(s,l) for s,l in ((0,level),(1,level),(1,level+1),(0,level+1))]
            tex=[]; normals=[]
            for side,z in ((0,z0),(1,z0),(1,z1),(0,z1)):
                t=(z-520)/2300
                tex.append(uvs[side]*(1-t)+uvs[3-side]*t)
                n=norms[side]*(1-t)+norms[3-side]*t
                n[2]=(d1-d0)/(z1-z0)*np.cos(np.pi/12)
                normals.append(n/np.linalg.norm(n))
            for ix,tri in enumerate(((0,1,2),(0,2,3))):
                order=[quad[j] for j in tri]
                points=np.array([vertices[j] for j in order])
                normal=np.array([normals[j] for j in tri]); uv=np.array([tex[j] for j in tri])
                e=np.diff(points[[0,1,0,2]],axis=0)[::2]
                assert np.cross(*e)@normal.mean(0)>0
                tangent,bitangent=np.linalg.solve(uv[1:]-uv[0],e)
                tangent=tangent-np.sum(normal*tangent,axis=1,keepdims=True)*normal
                tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
                b=np.cross(normal,tangent); b*=np.sign(b@bitangent)[:,None]
                face=([first,second][ix] if level==0 else len(face_ids))
                for target,value in [(face_ids,order),(tangents,tangent.tolist()),(binormals,b.tolist()),
                                     (material,material[first]),(smoothing,smoothing[first])]:
                    if face==len(target):target.append(value)
                    else:target[face]=value
                for name,values in [('Normal',normal),('UV',uv)]:
                    buf,indices=layers[name]; ids=list(range(len(buf),len(buf)+3));buf.extend(values.tolist())
                    if face==len(indices):indices.append(ids)
                    else:indices[face]=ids
    def store(node,name,kind,value):
        node.one(name).props[0]=k.array(kind,np.asarray(value).ravel())
    ix=np.array(face_ids,dtype=np.int32);ix[:,2]=-1-ix[:,2]
    store(geo,'PolygonVertexIndex','i',ix);store(geo,'Vertices','d',vertices)
    edges={}
    for i,face in enumerate(face_ids):
        for j,v in enumerate(face):edges.setdefault(tuple(sorted((v,face[(j+1)%3]))),3*i+j)
    store(geo,'Edges','i',list(edges.values()))
    for name,field,indices in [('Normal','Normals','NormalsIndex'),('UV','UV','UVIndex')]:
        node=geo.one('LayerElement'+name); vals,ids=layers[name]
        store(node,field,'d',vals);store(node,indices,'i',ids)
    for name,field,kind,values in [('Material','Materials','i',material),('Smoothing','Smoothing','i',smoothing),
                                   ('Tangent','Tangents','d',tangents),('Binormal','Binormals','d',binormals)]:
        store(geo.one('LayerElement'+name),field,kind,values)
    fbx=out/src.name;fbx.write_bytes(k.write_bytes(doc))
    candidate=unpack(fbx);protected=np.setdiff1d(np.arange(len(mesh['tris'])),wall)
    for key in ('tris','uv','slots','normals'):
        np.testing.assert_array_equal(candidate[key][protected],mesh[key][protected])
    for fn in (np.min,np.max):
        np.testing.assert_array_equal(fn(candidate['vertices'],axis=0),fn(mesh['vertices'],axis=0))
    assert len(rings)==48 and len(candidate['tris'])==896 and candidate['names']==base['slots']
    write(out/'admission.json',dict(fbx=str(fbx),sha256=digest(fbx),sourceSHA=base['sha256'],profileCm=profile,
        new=len(candidate['tris']),protected=len(protected),changedOriginal=wall.tolist(),slots=base['slots'],materials=base['materials'],
        nearestLadderMount=nearest_ladder_mount()))

if __name__=='__main__':
    build()
