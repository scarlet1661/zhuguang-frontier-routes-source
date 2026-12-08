"""One private sample: recess two existing painted container side walls within their original box."""
import sys
from pathlib import Path

import numpy as np

from yard_stack_detail import current, digest, out, read
from review import arr, k, unpack, write


def tray(width, height):
    """x/z at the original face, followed by depth from its outer plane, in cm."""
    def ring(border, cut, depth):
        l,r,b,t=border,width-border,border,height-border
        return [(l+cut,b,depth),(r-cut,b,depth),(r,b+cut,depth),(r,t-cut,depth),
                (r-cut,t,depth),(l+cut,t,depth),(l,t-cut,depth),(l,b+cut,depth)]
    vertices=[(0,0,0),(width,0,0),(width,height,0),(0,height,0)]
    vertices+=ring(44,46,0)+ring(105,40,38)
    triangles=[]
    for side in range(4):
        a,b=side,(side+1)%4
        p,q=4+2*side,5+2*side
        triangles.extend([(a,b,q),(a,q,p),(b,4+(2*side+2)%8,q)])
    for i in range(8):
        a,b=4+i,4+(i+1)%8
        triangles.extend([(a,b,b+8),(a,b+8,a+8)])
    triangles.extend([(12,12+i,13+i) for i in range(1,7)])
    return np.array(vertices),np.array(triangles)[:,[0,2,1]]


def main():
    src=Path(read(current/'admission.json')['fbx'])
    assert digest(src)==read(current/'admission.json')['fbxSHA']
    mesh=unpack(src)
    doc=k.read(src)
    g=next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
    deleted=np.array([282,283,294,295])   # East row, middle stack, middle and upper tiers.
    keep=np.ones(len(mesh['indices']),bool)
    keep[deleted]=False
    vertices=mesh['vertices'].tolist()
    faces=mesh['indices'][keep].tolist()
    norms=[];uvs=[];tangents=[];bitangents=[];slots=[]
    for i in deleted[::2]:
        pts=mesh['tris'][i:i+2].reshape(-1,3)
        lo,hi=pts.min(0),pts.max(0)
        assert hi[1]==lo[1] and np.allclose(hi-lo,[1120,0,710])
        shape,indices=tray(hi[0]-lo[0],hi[2]-lo[2])
        points=lo+shape[:,[0,2,1]]*[1,-1,1]
        ids=[]
        old_ids=np.unique(mesh['indices'][i:i+2])
        for j,point in enumerate(points):
            if j<4:
                match,=old_ids[np.all(mesh['vertices'][old_ids]==point,axis=1)]
                ids.append(int(match))
            else:
                ids.append(len(vertices));vertices.append(point.tolist())
        original_uv=mesh['uv'][i:i+2].reshape(-1,2)
        affine=np.c_[pts[:,0]-lo[0],pts[:,2]-lo[2],np.ones(len(pts))]
        coeff=np.linalg.lstsq(affine,original_uv,rcond=None)[0]
        assert np.allclose(affine@coeff,original_uv)
        for ix in indices:
            tri=points[ix]
            n=np.cross(tri[1]-tri[0],tri[2]-tri[0]);n/=np.linalg.norm(n)
            assert n[1]>0
            tangent=np.array([1.,0.,0.])-n*n[0];tangent/=np.linalg.norm(tangent)
            bit=np.cross(tangent,n)
            norms.extend([n]*3);tangents.extend([tangent]*3);bitangents.extend([bit]*3)
            faces.append([ids[j] for j in ix])
            uvs.extend(np.c_[shape[ix,0],shape[ix,1],np.ones(3)]@coeff)
            slots.append(mesh['slots'][i])
    def assign(node,key,data):
        field=node.one(key)
        field.props[0]=k.array(chr(field.props[0][0]),np.asarray(data).ravel())
    faces=np.asarray(faces)
    encoded=faces.copy();encoded[:,2]=-encoded[:,2]-1
    assign(g,'Vertices',vertices);assign(g,'PolygonVertexIndex',encoded)
    edges={}
    for corner,(a,b) in enumerate(zip(faces.ravel(),np.roll(faces,-1,axis=1).ravel())):
        edges.setdefault(tuple(sorted((int(a),int(b)))),corner)
    assign(g,'Edges',list(edges.values()))
    for layer,field,dim,new in [('Normal','Normals',3,norms),('UV','UV',2,uvs)]:
        node=g.one('LayerElement'+layer)
        old=arr(node,field).reshape(-1,dim)
        key=field+'Index'
        indices=arr(node,key).reshape(-1,3)[keep].ravel()
        assign(node,field,np.vstack((old,new)))
        assign(node,key,np.r_[indices,len(old)+np.arange(len(new))])
    for layer,new in [('Tangent',tangents),('Binormal',bitangents)]:
        node=g.one('LayerElement'+layer);field=layer+'s'
        assign(node,field,np.vstack((arr(node,field).reshape(-1,3,3)[keep].reshape(-1,3),new)))
    for layer,field,new in [('Material','Materials',slots),('Smoothing','Smoothing',np.ones(len(slots),int))]:
        node=g.one('LayerElement'+layer);assign(node,field,np.r_[arr(node,field)[keep],new])
    candidate=out/'SM_W11_Yard_E3_PressedStudy.fbx'
    candidate.write_bytes(k.write_bytes(doc))
    check=unpack(candidate); num=int(keep.sum())
    for field in ('tris','normals','uv','slots'):
        assert np.array_equal(check[field][:num],mesh[field][keep])
    assert check['names']==mesh['names']
    assert np.array_equal(check['vertices'].min(0),mesh['vertices'].min(0)) and np.array_equal(check['vertices'].max(0),mesh['vertices'].max(0))
    assert len(check['tris'])==1036 and np.array_equal(check['indices'],faces)
    report=dict(source=str(src),sourceSHA=digest(src),candidate=str(candidate),sha256=digest(candidate),
        removedFaces=deleted.tolist(),unchangedTriangles=num,addedTriangles=len(slots),total=len(faces),
        paintedFaceSizeCm=[1120,710],frameCm=44,bevelWidthCm=61,insetCm=38,
        materials=check['names'],slotsUsed=[int(x) for x in np.unique(slots)],
        unchangedBounds=True,installed=False,unrealVerified=False,gpuVerified=False)
    write(out/'panel-study.json',report)
    print(report)


if __name__=='__main__':
    main()
