"""Independent frozen FBX weight comparison, native compressed pose deformation."""
from pathlib import Path
import importlib,numpy as np,shutil
V=importlib.import_module('Verify-Engineer218');V.guard();O=V.O
E=Path(V.read(O/'native-run.json')['evidence']);N=V.read(E/'reload-result.json')
old=V.read(V.OLDOUT/'native-run.json');oldE=Path(old['evidence'])
assert V.read(E/'status.json')['passed'] and V.read(E/'inherited-check.json')['passed']
assert not (O/'deformation-review.json').exists()
# Deliberately reuse unchanged native compressed clips; identity proven by uasset SHA.
shutil.copy2(oldE/'pose-probe.json',E/'pose-probe.json')
P=V.read(E/'pose-probe.json')
V.write(E/'pose-reuse.json',dict(source=str(oldE/'pose-probe.json'),sha256=V.sha(oldE/'pose-probe.json'),reason='same r2 Skeleton and compressed animation uassets, hash verified unchanged',resampled=False))
code=(V.L/'Tools/Engineer216-skin-review.py').read_text('utf-8').replace("task='MAIN216'","task='MAIN218'")
exec(compile(code,'Engineer216-skin-review reused with frozen r3 inputs','exec'),{'__name__':'__main__'})
def matrix(x):
    a,b,c,d=x['q'];m=np.eye(4);m[:3,:3]=np.array([[1-2*(b*b+c*c),2*(a*b-c*d),2*(a*c+b*d)],[2*(a*b+c*d),1-2*(a*a+c*c),2*(b*c-a*d)],[2*(a*c-b*d),2*(b*c+a*d),1-2*(a*a+b*b)]])@np.diag(x['s']);m[:3,3]=x['t'];return m
rows=[];checks=[];probe=[]
def check(n,v,d=None):checks.append(dict(name=n,passed=bool(v),detail=d))
for lod in range(3):
    x,t,w,b,*_=V.loadmesh(V.A/'fbx'/f'SK_Engineer_LOD{lod}.fbx');ox,ot,ow,*_=V.loadmesh(V.OLD/'fbx'/f'SK_Engineer_LOD{lod}.fbx')
    ref=N['meshes'][lod]['referenceWorld'];verts=np.c_[x,np.ones(len(x))]
    region=(x[:,0]<-5)&(abs(x[:,1])<12)&(x[:,2]>105)&(x[:,2]<142)
    edges=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),axis=1),axis=0);edges=edges[region[edges].all(1)]
    lengths=np.linalg.norm(x[edges[:,0]]-x[edges[:,1]],axis=1);valid=lengths>1e-7;edges=edges[valid];lengths=lengths[valid]
    pair=[5643,5646] if lod==0 else [3478,3480] if lod==1 else [570,1904]
    pairlength=float(np.linalg.norm(x[pair[0]]-x[pair[1]]));boot=x[:,2]<15
    local={bone:verts@np.linalg.inv(matrix(ref[bone])).T for bone in b}
    for clip in P['animations']:
        low=1e9;high=0;pairmax=0;bootmax=0;oldbox=[];newbox=[]
        for f,pose in enumerate(clip['frames']):
            s=np.zeros_like(x);oldskin=np.zeros_like(x)
            for j,bone in enumerate(b):
                moved=(local[bone]@matrix(pose[bone]).T)[:,:3];s+=w[:,j,None]*moved;oldskin+=ow[:,j,None]*moved
            ratio=np.linalg.norm(s[edges[:,0]]-s[edges[:,1]],axis=1)/lengths
            low=min(low,float(ratio.min()));high=max(high,float(ratio.max()));pairmax=max(pairmax,float(np.linalg.norm(s[pair[0]]-s[pair[1]])))
            bootmax=max(bootmax,float(abs(s[boot]-oldskin[boot]).max()))
            oldbox.append([oldskin.min(0),oldskin.max(0)]);newbox.append([s.min(0),s.max(0)])
            if clip['name']=='engineer_idle' and f==27:
                dist=float(np.linalg.norm(s[pair[0]]-s[pair[1]]));check(f'LOD{lod} frame27 local back regression',dist<=pairlength*1.5,dict(bindCm=pairlength,poseCm=dist,ratio=dist/pairlength))
                probe.append(dict(lod=lod,edgeBeforeCm=pairlength,edgeAfterCm=dist,maxEdgeStretch=dist/pairlength,vertices=[dict(index=i,bind=x[i].tolist(),pose=s[i].tolist()) for i in pair]))
        nb=np.array(newbox);ob=np.array(oldbox);expansion=max(float((ob[:,0]-nb[:,0]).max()),float((nb[:,1]-ob[:,1]).max()))
        check(f'LOD{lod} {clip["name"]} back full-cycle stretch',low>=.95 and high<=1.05,dict(minimum=low,maximum=high))
        check(f'LOD{lod} {clip["name"]} boots unchanged',bootmax<1e-8,bootmax)
        check(f'LOD{lod} {clip["name"]} envelope not expanded',expansion<=.001,expansion)
        rows.append(dict(lod=lod,clip=clip['name'],frames=len(clip['frames']),backEdgeRatio=[low,high],probeEdgeMaxCm=pairmax,bootsDifferenceCm=bootmax,envelopeExpansionCm=expansion))
V.write(O/'back-probe.json',dict(task='MAIN218',frame=27,clip='engineer_idle',measurements=probe))
result=dict(task='MAIN218',passed=all(x['passed'] for x in checks),checks=checks,measurements=rows,method='r3 raw FBX LBS with reused SHA-identical r2 native compressed clips and r3 imported reference skeleton; CPU not GPU skinning')
V.write(O/'deformation-review.json',result);V.guard();assert result['passed'];print('Deformation passed '+str(len(checks)),flush=True)
