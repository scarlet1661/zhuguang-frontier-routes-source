"""Repair only two zero UV0 tangent corners in engineering copies of frozen FBX."""
import importlib.util, struct, zlib
import numpy as np
from prepare import P,E,L,read,write,sha

sp=importlib.util.spec_from_file_location('fbx603',P/'ART-FUT-DETAIL-02-cockpit-equipment-v1/staging-p3/source/fbx_raw.py')
raw=importlib.util.module_from_spec(sp);sp.loader.exec_module(raw)

def rewrite(source,target,arrays):
    b=source.read_bytes();wide=struct.unpack_from('<I',b,23)[0]>=7500
    fmt='<QQQ' if wide else '<III';h=25 if wide else 13;null=b'\0'*h
    def node(o,path):
        end,count,size=struct.unpack_from(fmt,b,o);start=o;o+=h-1
        n=b[o];name=b[o+1:o+1+n];o+=n+1;p=b[o:o+size];o+=size;children=[]
        tag=name.decode()
        if tag in ('LayerElementTangent','LayerElementBinormal'):
            assert p[:1]==b'I';tag+='#'+str(struct.unpack_from('<i',p,1)[0])
        path=path+(tag,)
        while o<end-h:
            child,o=node(o,path);children.append(child)
        trailing=b[o:end];assert trailing in (b'',null)
        if path in arrays:
            assert count==1 and p[:1]==b'd'
            data=np.asarray(arrays[path],dtype='<f8').tobytes();packed=zlib.compress(data)
            p=b'd'+struct.pack('<III',len(data)//8,1,len(packed))+packed
        return (name,count,p,children,trailing),end
    nodes=[];o=27
    while b[o:o+h]!=null:
        q,o=node(o,());nodes.append(q)
    tail=b[o:]
    def emit(n,start):
        name,count,p,children,trailing=n;offset=start+h+len(name)+len(p);parts=[]
        for child in children:
            data=emit(child,offset);parts.append(data);offset+=len(data)
        return struct.pack(fmt,offset+len(trailing),count,len(p))+bytes([len(name)])+name+p+b''.join(parts)+trailing
    out=b[:27]
    for q in nodes:out+=emit(q,len(out))
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(out+tail)
    # All nodes/properties must remain identical except the selected two vector arrays.
    def compare(a,c,path=()):
        assert len(a)==len(c)
        for x,y in zip(a,c):
            assert x[0]==y[0];tag=x[0]
            if tag in ('LayerElementTangent','LayerElementBinormal'):tag+='#'+str(x[1][0])
            p=path+(tag,)
            if p not in arrays:assert x[1]==y[1],p
            compare(x[2],y[2],p)
    compare(raw.parse_fbx(source),raw.parse_fbx(target))

report=[]
for row in read(E/'cpu.json')['mapping']:
    if row['lod']==2:continue
    source=P/row['fbx'];assert sha(source)==row['sha256']
    top=raw.parse_fbx(source);geo=raw.find(raw.find(top,'Objects')[0][2],'Geometry')[0]
    m=raw.model_mesh(source,source.stem)
    t=np.array(raw._layer(geo,'LayerElementTangent','Tangents','TangentsIndex')['UVMap']).reshape(-1,3,3)
    b=np.array(raw._layer(geo,'LayerElementBinormal','Binormals','BinormalsIndex')['UVMap']).reshape(-1,3,3)
    n=np.array(next(iter(m['normals'].values()))).reshape(-1,3,3)
    pos=np.array(m['vertices'])[m['polygons']];uv=np.array(m['uvs']['UVMap']).reshape(-1,3,2)
    bad=np.argwhere(np.linalg.norm(t,axis=2)<.01);assert len(bad)==1
    for f,k in bad:
        a,c=pos[f,1:]-pos[f,0];u,v=uv[f,1:]-uv[f,0];det=u[0]*v[1]-u[1]*v[0];assert abs(det)>1e-12
        du=(a*v[1]-c*u[1])/det;dv=(c*u[0]-a*v[0])/det;normal=n[f,k]/np.linalg.norm(n[f,k])
        tangent=du-normal*np.dot(normal,du);tangent/=np.linalg.norm(tangent)
        bitangent=np.cross(normal,tangent);bitangent*=1 if np.dot(bitangent,dv)>0 else -1
        t[f,k]=tangent;b[f,k]=bitangent
    # Rewrite only UVMap layers; SourceProjection tangent arrays are left byte-for-byte.
    replacements={};prefix=('Objects','Geometry')
    # Both layers share the same node path. Locate the UVMap node by its Name first.
    for kind,data,values in [('LayerElementTangent','Tangents',t),('LayerElementBinormal','Binormals',b)]:
        layers=raw.find(geo[2],kind);assert raw.find(layers[0][2],'Name')[0][1][0]==b'UVMap'
        assert len(layers)==2
        replacements[prefix+(kind+'#0',data)]=values.ravel().tolist()
    target=E/'basis-fix'/source.name
    rewrite(source,target,replacements)
    report.append(dict(lod=row['lod'],source=str(source),sourceSHA256=sha(source),fixed=str(target),fixedSHA256=sha(target),corners=bad.tolist()))
write(E/'basis-fix.json',dict(passed=True,rows=report,geometryNormalsUVMaterialsUnchanged=True,
    reason='Frozen UV0 has one zero tangent corner per LOD0/1. UE recomputation creates three/two zero corners. Preserve supplied basis and repair only the two original zero corners from their triangle UV derivatives.'))
