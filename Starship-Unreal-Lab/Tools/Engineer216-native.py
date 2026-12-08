"""Fixed MAIN216 isolated NullRHI import and independent process reload."""
from pathlib import Path
import os,json,hashlib,traceback,math
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_ENGINEER216_FIXED')=='MAIN216'
assert json.loads((ROOT/'engineer216-marker.json').read_text('utf-8'))['task']=='MAIN216'
PLAN=json.loads((ROOT/'Input/plan.json').read_text('utf-8'));EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary
SM=U.get_default_object(U.SkeletalMeshEditorSubsystem);AP=U.AnimPoseExtensions
BASE='/Game/Engineer216';RELOAD=(ROOT/'import-result.json').exists();PHASE='reload' if RELOAD else 'import'
R=dict(task='MAIN216',phase=PHASE,checks=[],meshes=[],animations=[],completed=False,gpuVerified=False,installed=False)
def check(n,v,d=None,soft=False):
    R['checks'].append(dict(name=n,passed=bool(v),detail=d))
    if not v and not soft:raise AssertionError(n)
def save(a):check('save '+a.get_name(),EA.save_loaded_asset(a,False))
def vals(v):return [v.x,v.y,v.z]
def transform(t):
    q=t.rotation
    return dict(t=vals(t.translation),q=[q.x,q.y,q.z,q.w],s=vals(t.scale3d))
def opts(skeleton=None,anim=False):
    o=U.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_mesh=not anim,import_as_skeletal=True,import_materials=False,import_textures=False,import_animations=anim,create_physics_asset=False,mesh_type_to_import=U.FBXImportType.FBXIT_ANIMATION if anim else U.FBXImportType.FBXIT_SKELETAL_MESH).items():o.set_editor_property(k,v)
    if skeleton:o.set_editor_property('skeleton',skeleton)
    data=o.anim_sequence_import_data if anim else o.skeletal_mesh_import_data
    for k,v in dict(convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,import_uniform_scale=1.0).items():data.set_editor_property(k,v)
    if anim:
        data.set_editor_property('use_default_sample_rate',True)
    else:
        data.set_editor_property('normal_import_method',U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        data.set_editor_property('update_skeleton_reference_pose',False)
        data.set_editor_property('use_t0_as_ref_pose',False)
    return o
def imp(file,name,path,options=None):
    t=U.AssetImportTask();t.filename=str(ROOT/'Input'/file);t.destination_path=path;t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False
    if options:t.options=options;t.factory=U.FbxFactory()
    AT.import_asset_tasks([t]);return list(t.imported_object_paths)
try:
    for name,h in PLAN['files'].items():
        with (ROOT/'Input'/name).open('rb') as f:check('input '+name,hashlib.file_digest(f,'sha256').hexdigest()==h)
    textures={}
    for kind in ('BaseColor','Normal','ORM'):
        name='T_Engineer_'+kind;path=BASE+'/Textures/'+name
        if not RELOAD:imp(name+'.png',name,BASE+'/Textures')
        tex=U.load_asset(path);check('texture '+kind,isinstance(tex,U.Texture2D))
        compression=U.TextureCompressionSettings.TC_NORMALMAP if kind=='Normal' else (U.TextureCompressionSettings.TC_MASKS if kind=='ORM' else U.TextureCompressionSettings.TC_DEFAULT)
        if not RELOAD:
            tex.set_editor_property('srgb',kind=='BaseColor');tex.set_editor_property('compression_settings',compression);tex.set_editor_property('flip_green_channel',False);save(tex)
        check('texture settings '+kind,tex.get_editor_property('srgb')==(kind=='BaseColor') and tex.get_editor_property('compression_settings')==compression and not tex.get_editor_property('flip_green_channel'));textures[kind]=tex
    if not RELOAD:
        mat=AT.create_asset('M_Engineer',BASE+'/Materials',U.Material,U.MaterialFactoryNew())
        for kind,sampler in [('BaseColor',U.MaterialSamplerType.SAMPLERTYPE_COLOR),('Normal',U.MaterialSamplerType.SAMPLERTYPE_NORMAL),('ORM',U.MaterialSamplerType.SAMPLERTYPE_MASKS)]:
            node=ME.create_material_expression(mat,U.MaterialExpressionTextureSampleParameter2D);node.set_editor_property('parameter_name',kind);node.set_editor_property('texture',textures[kind]);node.set_editor_property('sampler_type',sampler)
            outputs=[('RGB',U.MaterialProperty.MP_BASE_COLOR)] if kind=='BaseColor' else ([('RGB',U.MaterialProperty.MP_NORMAL)] if kind=='Normal' else [('R',U.MaterialProperty.MP_AMBIENT_OCCLUSION),('G',U.MaterialProperty.MP_ROUGHNESS),('B',U.MaterialProperty.MP_METALLIC)])
            for output,prop in outputs:check('material connection '+kind+output,ME.connect_material_property(node,output,prop))
        ME.set_base_material_usage(mat,U.MaterialUsage.MATUSAGE_SKELETAL_MESH,True)
        ME.recompile_material(mat);save(mat)
        mi=AT.create_asset('MI_Engineer',BASE+'/Materials',U.MaterialInstanceConstant,U.MaterialInstanceConstantFactoryNew());ME.set_material_instance_parent(mi,mat);save(mi)
    mat=U.load_asset(BASE+'/Materials/M_Engineer');mi=U.load_asset(BASE+'/Materials/MI_Engineer')
    check('skeletal material permutation enabled',ME.has_material_usage(mat,U.MaterialUsage.MATUSAGE_SKELETAL_MESH))
    check('opaque single-sided',mat.get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE and not mat.get_editor_property('two_sided'))
    skeleton=None;meshes=[]
    for lod in range(3):
        name='SK_Engineer_LOD'+str(lod);path=BASE+'/Meshes/'+name
        if not RELOAD:imp(name+'.fbx',name,BASE+'/Meshes',opts(skeleton))
        mesh=U.load_asset(path);check('skeletal mesh '+name,isinstance(mesh,U.SkeletalMesh));sk=mesh.get_editor_property('skeleton')
        if skeleton is None:skeleton=sk
        check(name+' shared skeleton',sk==skeleton)
        if not RELOAD:
            slots=mesh.get_editor_property('materials');slots[0].set_editor_property('material_interface',mi);mesh.set_editor_property('materials',slots);save(mesh);save(sk)
        ref=AP.get_reference_pose(sk);names=[str(x) for x in AP.get_bone_names(ref)]
        check(name+' exactly 22 root bones',len(names)==22 and set(names)==set(PLAN['requiredBones']) and names[0]=='root',names,True)
        reference={n:transform(AP.get_bone_pose(ref,n,U.AnimPoseSpaces.WORLD)) for n in names}
        root=reference[names[0]];check(name+' identity root',max(abs(x) for x in root['t'])<.001 and max(abs(x) for x in root['q'][:3])<1e-5 and max(abs(x-1) for x in root['s'])<1e-5,root,True)
        bounds=mesh.get_imported_bounds();origin=bounds.origin;extent=bounds.box_extent;actual=[vals(origin-extent),vals(origin+extent)]
        error=max(abs(a-b) for aa,bb in zip(actual,PLAN['meshes'][lod]['bounds']) for a,b in zip(aa,bb))
        check(name+' centimeter bind bounds',error<.02,dict(bounds=actual,errorCm=error),True)
        check(name+' no physics',mesh.get_editor_property('physics_asset') is None,None,True)
        row=dict(name=name,skeleton=sk.get_path_name(),boneNames=names,referenceWorld=reference,bounds=actual,vertices=SM.get_num_verts(mesh,0),materialSlots=len(mesh.get_editor_property('materials')));R['meshes'].append(row);meshes.append(mesh)
    if not RELOAD:
        for lod in (1,2):check('import LOD '+str(lod),SM.import_lod(meshes[0],lod,str(ROOT/'Input'/('SK_Engineer_LOD'+str(lod)+'.fbx')))==lod)
        save(meshes[0])
    check('three imported LODs',SM.get_lod_count(meshes[0])==3)
    R['lodVertexCounts']=[SM.get_num_verts(meshes[0],i) for i in range(3)]
    for clip,duration in [('engineer_idle',4),('engineer_walk',1),('engineer_wait',6)]:
        path=BASE+'/Animations/'+clip
        if not RELOAD:imp(clip+'.fbx',clip,BASE+'/Animations',opts(skeleton,True))
        anim=U.load_asset(path);check('animation '+clip,isinstance(anim,U.AnimSequence))
        check(clip+' shared skeleton',anim.get_editor_property('skeleton')==skeleton)
        check(clip+' no root motion',not anim.get_editor_property('enable_root_motion'))
        length=U.AnimationLibrary.get_sequence_length(anim);check(clip+' duration',abs(length-duration)<1e-5,length,True)
        frames=[];options=U.AnimPoseEvaluationOptions();options.optional_skeletal_mesh=meshes[0]
        for frame in range(duration*30+1):
            pose=AP.get_anim_pose_at_time(anim,frame/30,options);check(clip+' valid pose '+str(frame),AP.is_valid(pose))
            frames.append({n:transform(AP.get_bone_pose(pose,n,U.AnimPoseSpaces.WORLD)) for n in PLAN['requiredBones']})
        delta=max(abs(a-b) for frame in frames for key in ('t','s','q') for a,b in zip(frame['root'][key],frames[0]['root'][key]))
        loop=max(abs(a-b) for n in PLAN['requiredBones'] for key in ('t','s','q') for a,b in zip(frames[0][n][key],frames[-1][n][key]))
        check(clip+' stationary root',delta<1e-4,delta,True);check(clip+' seamless loop',loop<.001,loop,True)
        check(clip+' animated identity root',all(max(abs(x) for x in f['root']['t'])<.01 and max(abs(x) for x in f['root']['q'][:3])<1e-5 and max(abs(x-1) for x in f['root']['s'])<1e-5 for f in frames),None,True)
        check(clip+' head remains human scale',all(140<f['head']['t'][2]<170 for f in frames),[min(f['head']['t'][2] for f in frames),max(f['head']['t'][2] for f in frames)],True)
        if not RELOAD:save(anim)
        R['animations'].append(dict(name=clip,duration=length,frames=frames,rootDelta=delta,loopError=loop))
    R.update(completed=True,passed=all(x['passed'] for x in R['checks']))
except BaseException as ex:R.update(passed=False,error=str(ex),traceback=traceback.format_exc())
finally:(ROOT/(PHASE+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),encoding='utf-8')
print('MAIN216 '+PHASE+' '+str(R['passed']))
if not R['completed']:raise RuntimeError(R['error'])
