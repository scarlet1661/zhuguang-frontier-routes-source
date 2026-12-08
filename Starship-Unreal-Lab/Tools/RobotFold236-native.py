"""MAIN236 isolated native binding/fold tests. No renderer, source map or save access."""
from pathlib import Path
import os,json,hashlib,traceback,math
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_ROBOT236_FIXED')=='MAIN236'
assert json.loads((ROOT/'robot236-marker.json').read_text('utf-8'))['task']=='MAIN236'
P=json.loads((ROOT/'Input/plan.json').read_text('utf-8'))
AP=U.AnimPoseExtensions;EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools()
SM=U.get_default_object(U.SkeletalMeshEditorSubsystem)
RELOAD=(ROOT/'import-result.json').exists();PHASE='reload' if RELOAD else 'import'
R=dict(task='MAIN236',phase=PHASE,checks=[],completed=False,gpu=False,installed=False)

def check(n,v,d=None):R['checks'].append(dict(name=n,passed=bool(v),detail=d))
def vals(v):return [v.x,v.y,v.z]
def tr(t):return dict(t=vals(t.translation),q=[t.rotation.x,t.rotation.y,t.rotation.z,t.rotation.w],s=vals(t.scale3d))
def native_transform(t,q,s):
    out=U.Transform();out.translation=U.Vector(*t);out.rotation=U.Quat(*q);out.scale3d=U.Vector(*s);return out
def smooth(f):f=max(0,min(1,f));return f*f*(3-2*f)
def quat_mul(a,b):
    x,y,z,w=a;X,Y,Z,W=b
    return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
def rotate(q,p):
    return quat_mul(quat_mul(q,[*p,0]),[-q[0],-q[1],-q[2],q[3]])[:3]
def setpose(pose,bone,t):
    result=AP.set_bone_pose(pose,t,bone,U.AnimPoseSpaces.WORLD)
    return result if result is not None else pose
try:
    for name,h in P['files'].items():
        with (ROOT/'Input'/name).open('rb') as f:check('input '+name,hashlib.file_digest(f,'sha256').hexdigest()==h)
    path='/Game/Robot236/SK_RobotA_Greybox'
    if not RELOAD:
        opt=U.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=True,import_materials=False,import_textures=False,import_animations=False,create_physics_asset=False,mesh_type_to_import=U.FBXImportType.FBXIT_SKELETAL_MESH).items():opt.set_editor_property(k,v)
        data=opt.skeletal_mesh_import_data
        for k,v in dict(convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,import_uniform_scale=1.0,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,update_skeleton_reference_pose=False,use_t0_as_ref_pose=False).items():data.set_editor_property(k,v)
        task=U.AssetImportTask();task.filename=str(ROOT/'Input/SK_RobotA_Greybox.fbx');task.destination_path='/Game/Robot236';task.destination_name='SK_RobotA_Greybox';task.automated=True;task.save=False;task.replace_existing=False;task.options=opt;task.factory=U.FbxFactory()
        AT.import_asset_tasks([task])
    mesh=U.load_asset(path);assert isinstance(mesh,U.SkeletalMesh),'skeletal mesh missing'
    sk=mesh.get_editor_property('skeleton');ref=AP.get_reference_pose(sk);names=[str(n) for n in AP.get_bone_names(ref)]
    check('exact independent 21 bone skeleton',len(names)==21 and set(names)==set(P['requiredBones']) and names[0]=='root',names)
    reference={n:tr(AP.get_bone_pose(ref,n,U.AnimPoseSpaces.WORLD)) for n in names};R['referenceWorld']=reference
    R['referenceLocal']={n:tr(AP.get_bone_pose(ref,n,U.AnimPoseSpaces.LOCAL)) for n in names}
    check('identity root',max(abs(v) for v in reference['root']['t']+reference['root']['q'][:3])<.001 and max(abs(v-1) for v in reference['root']['s'])<.001,reference['root'])
    for joint in P['rig']:
        check(joint['bone']+' native pivot',max(abs(a-b) for a,b in zip(reference[joint['bone']]['t'],joint['pivotUE']))<.002)
    bounds=mesh.get_imported_bounds();actual=[vals(bounds.origin-bounds.box_extent),vals(bounds.origin+bounds.box_extent)]
    check('scale1 centimeter bind bounds',max(abs(a-b) for aa,bb in zip(actual,P['bounds']) for a,b in zip(aa,bb))<.02,actual)
    slots=[str(s.get_editor_property('material_slot_name')) for s in mesh.get_editor_property('materials')]
    check('two named material slots',slots==P['materials'],slots)
    check('no physics asset created',mesh.get_editor_property('physics_asset') is None)
    R['verticesNative']=SM.get_num_verts(mesh,0);R['bounds']=actual;R['slots']=slots;R['skeleton']=sk.get_path_name()
    if not RELOAD:
        check('save mesh',EA.save_loaded_asset(mesh,False));check('save skeleton',EA.save_loaded_asset(sk,False))
    # Derive bone-local rigid points from actual imported native reference, not author rest axis labels.
    points=[]
    for vertex in P['vertices']:
        b=reference[vertex['bone']];q=b['q'];p=[a-c for a,c in zip(vertex['p'],b['t'])]
        points.append((vertex['bone'],rotate([-q[0],-q[1],-q[2],q[3]],p)))
    joints={j['bone']:j for j in P['rig']}
    samples=[]
    for i in range(121):
        f=i/120;pose=AP.get_reference_pose(sk)
        # F drives joints in world axes measured at ready pose; parent transforms are propagated by Unreal.
        mast=AP.get_bone_pose(pose,'mast_1',U.AnimPoseSpaces.WORLD)
        mt=tr(mast);mt['t'][2]+=-34.5*smooth((f-.15)/.70)
        pose=setpose(pose,'mast_1',native_transform(mt['t'],mt['q'],mt['s']))
        for suffix,sign in [('fl',1),('fr',-1),('bl',-1),('br',1)]:
            bone='steer_'+suffix;b=reference[bone];angle=math.radians(-sign*45*smooth((f-.8)/.2))
            q=quat_mul([0,0,math.sin(angle/2),math.cos(angle/2)],b['q'])
            pose=setpose(pose,bone,native_transform(b['t'],q,b['s']))
        frames={n:tr(AP.get_bone_pose(pose,n,U.AnimPoseSpaces.WORLD)) for n in names}
        xyz=[]
        for bone,p in points:
            b=frames[bone];q=rotate(b['q'],p);xyz.append([a+c for a,c in zip(q,b['t'])])
        lo=[min(p[j] for p in xyz) for j in range(3)];hi=[max(p[j] for p in xyz) for j in range(3)]
        samples.append(dict(f=f,bounds=[lo,hi],radial=max(math.hypot(p[0],p[1]) for p in xyz),mast=frames['mast_1']['t'],sensor=frames['sensor_pan']['t'],wheel=frames['wheel_fl']))
    R['foldSamples']=samples
    check('ready height153.6cm',abs(samples[0]['bounds'][1][2]-153.6)<.02)
    check('folded height119.1cm',abs(samples[-1]['bounds'][1][2]-119.1)<.02)
    check('folded mast descends34.5cm',abs(samples[-1]['sensor'][2]-samples[0]['sensor'][2]+34.5)<.002)
    check('121 poses within radial30.66cm',max(s['radial'] for s in samples)<30.66,max(s['radial'] for s in samples))
    check('floor remains at source support plane',all(-.01<s['bounds'][0][2]<.16 for s in samples),[min(s['bounds'][0][2] for s in samples),max(s['bounds'][0][2] for s in samples)])
    check('unfold height monotonic',all(a['bounds'][1][2]>=b['bounds'][1][2]-.001 for a,b in zip(samples,samples[1:])))
    R['completed']=True;R['passed']=all(c['passed'] for c in R['checks'])
except BaseException as ex:R.update(passed=False,error=str(ex),traceback=traceback.format_exc())
finally:(ROOT/(PHASE+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN236 '+PHASE+' passed='+str(R['passed']))
if not R['completed']:raise RuntimeError(R['error'])
