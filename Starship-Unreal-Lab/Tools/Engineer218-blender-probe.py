"""Read only source evaluation. Does not save blend, render, or export."""
from pathlib import Path
import bpy,json,numpy as np
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'Automation/Evidence/EngineerCharacterR3-20261028'
assert Path(bpy.data.filepath).resolve()==(ROOT.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006-NPC-engineer-v1/staging-p1-r3/source/Engineer_source.blend').resolve()
R=dict(task='MAIN218',method='Independent source .blend depsgraph evaluation, no rendering or export',gpu=False,clips=[],images=[])
sc=bpy.context.scene;arm=bpy.data.objects['Armature'];arm.animation_data_create();arm.animation_data.action=None
for p in arm.pose.bones:p.location=(0,0,0);p.rotation_quaternion=(1,0,0,0);p.scale=(1,1,1)
sc.frame_set(0)
R['sceneUnitScale']=sc.unit_settings.scale_length
cm=float(sc.unit_settings.scale_length)*100
for im in bpy.data.images:
    if im.source=='FILE':R['images'].append(dict(name=im.name,path=im.filepath,relative=im.filepath.startswith('//'),exists=Path(bpy.path.abspath(im.filepath)).is_file()))
for obj in [bpy.data.objects['SK_Engineer_LOD'+str(i)] for i in range(3)]:
    obj.hide_set(False);obj.hide_viewport=False
    bind=np.array([tuple(obj.matrix_world@v.co) for v in obj.data.vertices])*cm
    sole=bind[:,2]<bind[:,2].min()+.04
    masks=[sole&(bind[:,1]<0),sole&(bind[:,1]>0)]
    for name in ('engineer_idle','engineer_walk','engineer_wait'):
        act=bpy.data.actions[name];arm.animation_data.action=act
        if act.slots:arm.animation_data.action_slot=act.slots[0]
        first,last=map(lambda x:int(round(x)),act.frame_range);poses=[]
        for f in range(first,last+1):
            sc.frame_set(f);ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
            a=np.empty(len(mesh.vertices)*3,dtype=np.float64);mesh.vertices.foreach_get('co',a);a=a.reshape(-1,3)
            mat=np.array(obj.matrix_world);poses.append((a@mat[:3,:3].T+mat[:3,3])*cm);ev.to_mesh_clear()
        a=np.array(poses);mn=a.min((0,1));mx=a.max((0,1));row=dict(mesh=obj.name,clip=name,frames=last-first+1,boundsCm=[mn.tolist(),mx.tolist()],radiusCm=float(np.linalg.norm(a[:,:,:2],axis=2).max()),loopMaxCm=float(abs(a[0]-a[-1]).max()))
        if name=='engineer_walk':
            speeds=[];slips=[];pairs=[]
            for side,mask in enumerate(masks):
                if mask.sum()<3:continue
                for f in range(len(a)-1):
                    b=a[f:f+2,mask];z=b[:,:,2]
                    if z.max()>.2 or np.ptp(z,axis=1).max()>.05:continue
                    delta=b[1]-b[0];speeds.extend((-delta[:,0]*30).tolist());slips.extend(np.linalg.norm(delta[:,:2]+[47.89/30,0],axis=1).tolist());pairs.append([side,f])
            row.update(flatFootPairs=pairs,speedMedianCmS=float(np.median(speeds)) if speeds else None,maxSlipCmFrame=float(max(slips)) if slips else None)
        R['clips'].append(row)
assert not (OUT/'blender-source-probe.json').exists()
(OUT/'blender-source-probe.json').write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN218_SOURCE_PROBE_COMPLETE',flush=True)
