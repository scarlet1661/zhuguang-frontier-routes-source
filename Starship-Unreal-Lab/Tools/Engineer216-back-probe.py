"""Read-only localized deformation analysis after observed back-surface folds."""
from pathlib import Path
import importlib,importlib.util,numpy as np
V=importlib.import_module('Verify-EngineerCharacter216');V.guard()
E=Path(V.read(V.OUT/'native-run.json')['evidence']);N=V.read(E/'reload-result.json');P=V.read(E/'pose-probe.json')
s=importlib.util.spec_from_file_location('raw216back',V.ART/'source/fbx_raw.py');raw=importlib.util.module_from_spec(s);s.loader.exec_module(raw)
def matrix(x):
    a,b,c,d=x['q'];m=np.eye(4);m[:3,:3]=np.array([[1-2*(b*b+c*c),2*(a*b-c*d),2*(a*c+b*d)],[2*(a*b+c*d),1-2*(a*a+c*c),2*(b*c-a*d)],[2*(a*c-b*d),2*(b*c+a*d),1-2*(a*a+b*b)]])@np.diag(x['s']);m[:3,3]=x['t'];return m
rows=[]
for lod in range(3):
    t=raw.parse_fbx(V.ART/'fbx'/f'SK_Engineer_LOD{lod}.fbx');o=raw.find(t,'Objects')[0][2];connections=[x[1] for x in raw.find(raw.find(t,'Connections')[0][2],'C')]
    mods={x[1][0]:x[1][1].split(b'\0')[0].decode() for x in raw.find(o,'Model')};geo=raw.find(o,'Geometry')[0]
    xyz=np.array(raw.find(geo[2],'Vertices')[0][1][0]).reshape(-1,3)*[1,-1,1];vertices=np.c_[xyz,np.ones(len(xyz))];tri=np.array(raw.find(geo[2],'PolygonVertexIndex')[0][1][0]);tri=np.where(tri<0,-tri-1,tri).reshape(-1,3)
    poses=[x for x in P['animations'] if x['name']=='engineer_idle'][0]['frames'];frame=poses[27];skin=np.zeros_like(xyz);weights=[{} for _ in xyz]
    for cluster in raw.find(o,'Deformer'):
        if cluster[1][2]!=b'Cluster' or not raw.find(cluster[2],'Indexes'):continue
        bone=[mods[c[1]] for c in connections if c[0]==b'OO' and c[2]==cluster[1][0] and c[1] in mods][0]
        idx=np.array(raw.find(cluster[2],'Indexes')[0][1][0]);w=np.array(raw.find(cluster[2],'Weights')[0][1][0]);m=matrix(frame[bone])@np.linalg.inv(matrix(N['meshes'][lod]['referenceWorld'][bone]))
        skin[idx]+=w[:,None]*(vertices[idx]@m.T)[:,:3]
        for i,v in zip(idx,w):weights[i][bone]=float(v)
    # Back jacket centre, excluding arms, collar and belt: +X is forward.
    mask=(xyz[:,0]<-5)&(abs(xyz[:,1])<12)&(xyz[:,2]>105)&(xyz[:,2]<142)
    edges=np.unique(np.sort(np.concatenate((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]])),axis=1),axis=0)
    edges=edges[mask[edges].all(axis=1)];length=np.linalg.norm(xyz[edges[:,0]]-xyz[edges[:,1]],axis=1);after=np.linalg.norm(skin[edges[:,0]]-skin[edges[:,1]],axis=1);ratio=after/length
    i=int(np.argmax(ratio));edge=edges[i]
    rows.append(dict(lod=lod,regionVertices=int(mask.sum()),maxEdgeStretch=float(ratio[i]),edgeBeforeCm=float(length[i]),edgeAfterCm=float(after[i]),vertices=[dict(index=int(k),bind=xyz[k].tolist(),pose=skin[k].tolist(),weights=weights[k]) for k in edge]))
    np.savez_compressed(V.OUT/f'back-probe-lod{lod}.npz',bind=xyz,pose=skin,triangles=tri)
V.write(V.OUT/'back-probe.json',dict(task='MAIN216',frame=27,clip='engineer_idle',seconds=.9,method='CPU source weights with native compressed bone matrices; visible back folds at player view01',measurements=rows,sourceUnchanged=True))
print(rows)
