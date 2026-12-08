"""Independent LBS diagnostic from frozen FBX vertices/weights and UE evaluated poses.
This is CPU reconstruction, not a GPU image or installed movement test.
"""
from pathlib import Path
import importlib,importlib.util,json
import numpy as np
V=importlib.import_module('Verify-EngineerCharacter216');V.guard()
p=V.read(V.OUT/'native-run.json');EV=Path(p['evidence']);N=V.read(EV/'reload-result.json');P=V.read(EV/'pose-probe.json')
spec=importlib.util.spec_from_file_location('raw216skin',V.ART/'source/fbx_raw.py');raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
def matrix(x):
    a,b,c,d=x['q'];q=np.array([[1-2*(b*b+c*c),2*(a*b-c*d),2*(a*c+b*d)],[2*(a*b+c*d),1-2*(a*a+c*c),2*(b*c-a*d)],[2*(a*c-b*d),2*(b*c+a*d),1-2*(a*a+b*b)]])
    m=np.eye(4);m[:3,:3]=q@np.diag(x['s']);m[:3,3]=x['t'];return m
checks=[];rows=[]
def check(n,yes,d):checks.append(dict(name=n,passed=bool(yes),detail=d))
for lod in range(3):
    name='SK_Engineer_LOD'+str(lod);tree=raw.parse_fbx(V.ART/'fbx'/(name+'.fbx'));objs=raw.find(tree,'Objects')[0][2];con=[x[1] for x in raw.find(raw.find(tree,'Connections')[0][2],'C')]
    mods={x[1][0]:x[1][1].split(b'\x00')[0].decode() for x in raw.find(objs,'Model')};geo=raw.find(objs,'Geometry')[0]
    xyz=np.array(raw.find(geo[2],'Vertices')[0][1][0]).reshape(-1,3)*[1,-1,1];verts=np.c_[xyz,np.ones(len(xyz))];data={}
    ref=N['meshes'][lod]['referenceWorld']
    for cluster in raw.find(objs,'Deformer'):
        if cluster[1][2]!=b'Cluster' or not raw.find(cluster[2],'Indexes'):continue
        bone=[mods[c[1]] for c in con if c[0]==b'OO' and c[2]==cluster[1][0] and c[1] in mods];assert len(bone)==1
        indices=np.array(raw.find(cluster[2],'Indexes')[0][1][0]);weight=np.array(raw.find(cluster[2],'Weights')[0][1][0]);data[bone[0]]=(indices,weight,(np.linalg.inv(matrix(ref[bone[0]]))@verts[indices].T).T)
    for clip in P['animations']:
        skins=[]
        for frame in clip['frames']:
            skinned=np.zeros_like(xyz)
            for bone,(idx,w,local) in data.items():skinned[idx]+=w[:,None]*(local@matrix(frame[bone]).T)[:,:3]
            skins.append(skinned)
        s=np.array(skins);minimum=s.min((0,1));maximum=s.max((0,1));depth=maximum[0]-minimum[0];width=maximum[1]-minimum[1];height=maximum[2]-minimum[2];radius=float(np.linalg.norm(s[:,:,:2],axis=2).max())
        check(name+' '+clip['name']+' animated human scale',170<height<176,dict(heightCm=float(height),expectedCm='170..176'))
        check(name+' '+clip['name']+' animation radial envelope',radius<=30,dict(radiusCm=radius,maxCm=30))
        if clip['name']!='engineer_walk':check(name+' '+clip['name']+' standing depth',depth<=42,dict(depthCm=float(depth),maxCm=42))
        normalized=s
        row=dict(mesh=name,clip=clip['name'],nativeCompressedBoundsCm=[minimum.tolist(),maximum.tolist()],heightCm=float(height),radiusCm=radius,depthCm=float(depth))
        if clip['name']=='engineer_walk':
            estimates=[];slips=[];frame_pairs=[]
            sole=(xyz[:,2]<xyz[:,2].min()+.04)
            for side,mask in enumerate((sole&(xyz[:,1]<0),sole&(xyz[:,1]>0))):
                if mask.sum()<3:continue
                for i in range(len(normalized)-1):
                    contact=normalized[i:i+2,mask];z=contact[:,:,2]
                    if z.max()>.2 or np.ptp(z,axis=1).max()>.05:continue
                    delta=contact[1]-contact[0];speed=-delta[:,0]*30
                    estimates.extend(speed.tolist());slips.extend(np.linalg.norm(delta[:,:2]+[47.89/30,0],axis=1).tolist());frame_pairs.append(dict(side=side,frame=i,contacts=int(mask.sum()),medianTravelSpeed=float(np.median(speed))))
            row.update(nativeContactTravelSpeedMedianCmS=float(np.median(estimates)) if estimates else None,nativeContactSlipMaxCmFrame=float(max(slips)) if slips else None,nativeContactPairs=frame_pairs)
        if clip['name']=='engineer_walk' and lod<2:
            check(name+' compressed flat-foot travel speed',bool(estimates) and abs(float(np.median(estimates))-47.89)<.5,row.get('nativeContactTravelSpeedMedianCmS'))
            check(name+' compressed flat-foot slip',bool(slips) and max(slips)<.2,row.get('nativeContactSlipMaxCmFrame'))
        rows.append(row)
R=dict(task='MAIN216',method='CPU LBS reconstruction: original FBX control vertices/weights + native reference matrices + Unreal COMPRESSED evaluated bone poses. No diagnostic rescaling; input data are native cm. Formal GPU playback remains unverified.',checks=checks,passed=all(x['passed'] for x in checks),measurements=rows,gpuVerified=False,installed=False)
V.write(V.OUT/'skin-review.json',R);V.guard()
print(json.dumps(dict(passed=R['passed'],measurements=[{k:v for k,v in x.items() if k not in ('nativeContactPairs',)} for x in rows]),ensure_ascii=False))
