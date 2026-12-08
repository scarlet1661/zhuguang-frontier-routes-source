"""Read-only native follow-up: compressed animation, actual skin component and shared skeleton."""
from pathlib import Path
import json,os,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_ENGINEER216_FIXED')=='MAIN216'
assert json.loads((ROOT/'engineer216-marker.json').read_text('utf-8'))['task']=='MAIN216'
assert not (ROOT/'pose-probe.json').exists()
AP=U.AnimPoseExtensions;BASE='/Game/Engineer216';R=dict(task='MAIN216',gpu=False,installed=False,checks=[],animations=[])
def vec(v):return [v.x,v.y,v.z]
def tx(t):return dict(t=vec(t.translation),s=vec(t.scale3d),q=[t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w])
try:
    mesh=U.load_asset(BASE+'/Meshes/SK_Engineer_LOD0');sk=mesh.get_editor_property('skeleton');names=json.loads((ROOT/'Input/plan.json').read_text('utf-8'))['requiredBones']
    ref=AP.get_reference_pose(sk);R['referenceWorld']={n:tx(AP.get_bone_pose(ref,n,U.AnimPoseSpaces.WORLD)) for n in names}
    for clip,duration in [('engineer_idle',4),('engineer_walk',1),('engineer_wait',6)]:
        anim=U.load_asset(BASE+'/Animations/'+clip);o=U.AnimPoseEvaluationOptions();o.optional_skeletal_mesh=mesh;o.evaluation_type=U.AnimDataEvalType.COMPRESSED
        frames=[]
        for f in range(30*duration+1):
            pose=AP.get_anim_pose_at_time(anim,f/30,o)
            assert AP.is_valid(pose)
            frames.append({n:tx(AP.get_bone_pose(pose,n,U.AnimPoseSpaces.WORLD)) for n in names})
        # A real skeletal component can evaluate the asset under NullRHI,
        # without opening a level or a viewport.
        component=U.SkeletalMeshComponent();component.set_skeletal_mesh_asset(mesh)
        component.set_animation_mode(U.AnimationMode.ANIMATION_SINGLE_NODE);component.set_animation(anim);component.set_position(.25,False)
        R['animations'].append(dict(name=clip,frames=frames,componentBoneCount=component.get_num_bones(),componentRoot=str(component.get_bone_name(0))))
    R.update(completed=True)
except BaseException as e:R.update(completed=False,error=str(e),traceback=traceback.format_exc())
finally:(ROOT/'pose-probe.json').write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
if not R['completed']:raise RuntimeError(R['error'])
