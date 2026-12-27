"""Compile the original K-01 FBX pressings for the door section only.
The current Shipping containers strip the two carrier shells' CPU buffers.
Regenerate from the checked originals; do not hand-edit a second crate.
"""
from pathlib import Path
import sys,types,importlib,hashlib,zlib,base64,json,os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'Automation/Evidence/K01FirstHaul/pressure103'
INPUT={1:('b7ea6043c114f0bbe729bd5b79e61b88c9b52c74d097fa4f059a6f99df8de29f',6384),
       4:('45f8d19998d44a01f44879e553080c03fcd754b3a02cd757007f3b73c8e8a65f',11096)}

def field(node,name):
    only,=[q for q in node.elems if q.id==name.encode('ascii')]
    return only

def extract(parse,tier):
    import numpy as np
    name='SM_Insulated%d.fbx'%tier
    path=ROOT/name
    digest,triangles=INPUT[tier]
    proof=json.loads((ROOT/'proof.json').read_bytes())
    assert hashlib.sha256(path.read_bytes()).hexdigest()==proof['export'][name]==digest
    doc,version=parse(str(path))
    assert version==7400
    shape=field(field(doc,'Objects'),'Geometry')
    def channel(parent,key):
        return np.asarray(field(parent,key).props[0])
    def split(kind,key,d):
        el=field(shape,'LayerElement'+kind)
        assert field(el,'MappingInformationType').props[0]==b'ByPolygonVertex'
        vals=channel(el,key).reshape(-1,d)
        ref=field(el,'ReferenceInformationType').props[0]
        if ref==b'IndexToDirect':
            ix=channel(el,key+'Index')
            assert ix.min()>=0 and ix.max()<len(vals)
            vals=vals[ix]
        else:assert ref==b'Direct'
        assert len(vals)==3*triangles and np.isfinite(vals).all()
        return vals
    raw=channel(shape,'PolygonVertexIndex').reshape(-1,3).copy()
    assert len(raw)==triangles and (raw[:,:2]>=0).all() and (raw[:,2]<0).all()
    raw[:,2]=~raw[:,2]
    xyz=channel(shape,'Vertices').reshape(-1,3)*[100.,-100.,100.]
    sys.path.insert(0,str(HERE.parent))
    from freight_press import geometry
    source=geometry(tier==4)[0]
    assert raw.min()>=0 and raw.max()<len(xyz) and np.max(np.abs(xyz-source))<.00002
    p=xyz[raw.reshape(-1)]
    n=split('Normal','Normals',3)*[1,-1,1]
    u=split('Tangent','Tangents',3)*[1,-1,1]
    v=split('Binormal','Binormals',3)*[-1,1,-1]
    uv=split('UV','UV',2)*[1,-1]+[0,1]
    tangent=np.cross(n,u)
    flip=(np.sum(tangent*v,axis=1)<0).astype('f')
    assert np.abs(np.linalg.norm(n,axis=1)-1).max()<.001
    assert np.abs(np.linalg.norm(u,axis=1)-1).max()<.001
    # Y reflection makes the Blender loops clockwise for UE.
    tri=p.reshape(-1,3,3)
    face=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    assert (np.sum(face*n[::3],axis=1)<0).all()
    allrows=np.column_stack((p,n,u,uv,flip)).astype('<f4')
    rows,ix=np.unique(allrows,axis=0,return_inverse=True)
    ix=ix.reshape(-1)
    assert len(rows)<65536 and np.array_equal(rows[ix],allrows)
    payload=rows.tobytes()+ix.astype('<u2').tobytes()
    blob=base64.b64encode(zlib.compress(payload,9)).decode('ascii')
    assert zlib.decompress(base64.b64decode(blob,validate=True))==payload
    lines='\n'.join('        TEXT("'+blob[i:i+2952]+'"),' for i in range(0,len(blob),2952))
    return f'''// {name}  {digest}
static const FPress307& Press{tier}(){{
    static const FPress307 Data=[](){{
        const TCHAR* const Blocks[]={{
{lines}
        }};
        return ReadPress307(Blocks,{len(rows)},{len(ix)});
    }}();
    return Data;
}}
'''

def build():
    assert __debug__
    src=Path(os.environ.get('ProgramFiles','C:/Program Files'))/'Blender Foundation/Blender 5.2/5.2/scripts/addons_core/io_scene_fbx'
    mod=types.ModuleType('io_scene_fbx');mod.__path__=[str(src)];sys.modules[mod.__name__]=mod
    parse=importlib.import_module('io_scene_fbx.parse_fbx').parse
    return ''.join(extract(parse,i) for i in (1,4))

# A reproducible intermediate belongs beside the local author originals,
# not in a source checkpoint. A clean checkout can always reconstruct it.
DIGEST='9e25911d9d3e62182430f2446d671e58f793167385837fee165a45328371c0eb'
CACHE=ROOT/'section307.inl'

def stream(refresh=False):
    if CACHE.is_file() and not refresh:
        data=CACHE.read_bytes()
    else:
        data=build().encode('ascii')
    if hashlib.sha256(data).hexdigest()!=DIGEST:
        raise ValueError('K01 shipping press geometry differs from the verified export')
    return data.decode('ascii')

if __name__=='__main__':
    data=stream(True).encode('ascii')
    if not CACHE.exists():
        with CACHE.open('xb') as f:f.write(data)
    if stream().encode('ascii')!=data:raise ValueError('damaged section cache')
    print(CACHE.name,len(data),DIGEST)
