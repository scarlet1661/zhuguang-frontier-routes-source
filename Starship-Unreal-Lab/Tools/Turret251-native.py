"""Fixed MAIN251 native socket repair: original import policy, no socket compensation."""
from pathlib import Path
import os,json,math,hashlib,traceback
import unreal as U
ROOT=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_TURRET251_FIXED')=='MAIN251'
assert json.loads((ROOT/'turret251-marker.json').read_text())['task']=='MAIN251'
P=json.loads((ROOT/'Input251/plan.json').read_text('utf-8'))
PH=os.environ['WAYFARER_TURRET251_PHASE'];assert PH in ('create','verify','reload')
EA=U.EditorAssetLibrary;SM=U.get_default_object(U.StaticMeshEditorSubsystem);GS=U.GeometryScript_Collision
R=dict(task='MAIN251',phase=PH,checks=[],sockets=[],poses=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):R['checks'].append(dict(name=n,passed=bool(b),detail=d))
def a(v):return [v.x,v.y,v.z]
def v(a):return U.Vector(*a)
def distance(a,b):return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
def angle(a,b):
 dot=sum(x*y for x,y in zip(a,b));norm=math.sqrt(sum(x*x for x in a)*sum(x*x for x in b))
 return math.degrees(math.acos(max(-1.,min(1.,dot/norm))))
def save(o):assert EA.save_loaded_asset(o,False)
def buffer(m,lod):
 rows=[]
 for i in range(m.get_num_sections(lod)):
  vs,ts,ns,uv,tan=U.ProceduralMeshLibrary.get_section_from_static_mesh(m,lod,i)
  rows.append(dict(vertices=[a(x) for x in vs],triangles=[int(x) for x in ts],normals=[a(x) for x in ns],uv=[[x.x,x.y] for x in uv],material=m.get_material(SM.get_lod_material_slot(m,lod,i)).get_path_name()))
 return rows
try:
 src=ROOT/'Input251/SM_K01Def_barrels_LOD0.fbx';assert hashlib.sha256(src.read_bytes()).hexdigest()==P['socketFixSha']
 imported='/Game/Turret251/Imports/SM_K01Def_barrels_LOD0';path='/Game/Turret251/Meshes/SM_K01Def_barrels'
 if PH=='create':
  assert not EA.does_asset_exist(imported) and not EA.does_asset_exist(path)
  opt=U.FbxImportUI()
  for k,val in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,val)
  options=dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.)
  for k,val in options.items():opt.static_mesh_import_data.set_editor_property(k,val)
  t=U.AssetImportTask();t.filename=str(src);t.destination_path='/Game/Turret251/Imports';t.destination_name='SM_K01Def_barrels_LOD0';t.automated=True;t.save=False;t.replace_existing=False;t.options=opt;t.factory=U.FbxFactory();U.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  m=U.load_asset(imported);assert isinstance(m,U.StaticMesh)
  bindings={s['slot']:U.load_asset(s['asset']) for s in P['bindings']['slots']}
  for i,slot in enumerate(m.static_materials):m.set_material(i,bindings[str(slot.get_editor_property('imported_material_slot_name'))])
  m.set_editor_property('allow_cpu_access',True);save(m)
  m=EA.duplicate_asset(imported,path);assert m
  for lod in (1,2):assert SM.set_lod_from_static_mesh(m,lod,U.load_asset('/Game/Turret250/Imports/SM_K01Def_barrels_LOD'+str(lod)),0,True)==lod
  SM.set_lod_screen_sizes(m,[1.,.35,.1]);old=U.load_asset('/Game/Turret250/Meshes/SM_K01Def_barrels')
  GS.set_simple_collision_of_static_mesh(GS.get_simple_collision_from_static_mesh(old),m,U.GeometryScriptSetSimpleCollisionOptions(),U.GeometryScriptSetStaticMeshCollisionOptions());save(m)
 m=U.load_asset(path);old=U.load_asset('/Game/Turret250/Meshes/SM_K01Def_barrels');assert m and old
 ck('three LOD on one asset',SM.get_lod_count(m)==3)
 ck('collision exactly reused',GS.get_simple_collision_from_static_mesh(m).export_text()==GS.get_simple_collision_from_static_mesh(old).export_text())
 for lod in range(3):ck('LOD'+str(lod)+' geometry UV normals material buffers exactly preserved',buffer(m,lod)==buffer(old,lod))
 imp=m.get_editor_property('asset_import_data')
 settings={k:imp.get_editor_property(k) for k in ('convert_scene','convert_scene_unit','force_front_x_axis','import_uniform_scale')}
 ck('native import configuration',settings==dict(convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,import_uniform_scale=1.),settings)
 for n,s in P['interfaces']['G2']['muzzleSockets'].items():
  so=m.find_socket(n);ck(n+' native name without SOCKET prefix',so is not None and m.find_socket(s['socket']) is None);assert so
  pos=a(so.relative_location);direction=a(U.MathLibrary.get_forward_vector(so.relative_rotation));up=a(U.MathLibrary.get_up_vector(so.relative_rotation))
  d=dict(name=n,positionCm=pos,direction=direction,up=up,positionErrorCm=distance(pos,s['ue']),directionErrorDegrees=angle(direction,[1,0,0]),upErrorDegrees=angle(up,[0,0,1]))
  ck(n+' local position <=0.01cm',d['positionErrorCm']<=.01,d);ck(n+' forward <=0.01degree per E250-01',d['directionErrorDegrees']<=.01,d);R['sockets'].append(d)
 # E250-01 and G2 constrain position and forward, not roll. Preserve the measured
 # -Z up vector as a documentation discrepancy; never rotate the socket to hide it.
 R['rollObservation']='Native up is -Z, unlike the author +Z prediction. Current G2 is position+direction only; asymmetric full-transform attachments need a separate roll contract.'
 world=U.EditorLoadingAndSavingUtils.new_blank_map(False);assert world
 actors={}
 for site in ('T1','T2'):
  for part in P['assembly']['parts']:
   pid=part['partId'];mid=pid+'_'+site if pid=='base' else pid
   mesh=m if pid=='barrels' else U.load_asset('/Game/Turret250/Meshes/SM_K01Def_'+mid);assert mesh
   actor=U.EditorLevelLibrary.spawn_actor_from_class(U.StaticMeshActor,v([0,0,0]));comp=actor.static_mesh_component;comp.set_static_mesh(mesh);comp.set_mobility(U.ComponentMobility.MOVABLE);actors[site+'_'+pid]=actor
   if part['parent']:actor.attach_to_actor(actors[site+'_'+part['parent']],'',U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,U.AttachmentRule.KEEP_RELATIVE,False)
   actor.set_actor_relative_location(v(part['translationCm']),False,True)
   if pid=='base':actor.set_actor_location(v(P['sites'][site]['originUeCm']),False,True)
 for index,case in enumerate(P['interfaces']['oracle']['cases']):
  site=case['site'];j=case['joints']
  for pid in ('yaw','arm','carrier'):
   rot=U.Rotator(yaw=j['yawDeg'],pitch=0,roll=0) if pid=='yaw' else U.Rotator(pitch=j['armDeg'] if pid=='arm' else j['carrierPitchDeg'],yaw=0,roll=0)
   actors[site+'_'+pid].set_actor_relative_rotation(rot,False,True)
  comp=actors[site+'_barrels'].static_mesh_component
  for n,expected in case['muzzles'].items():
   pos=a(comp.get_socket_location(n));direction=a(U.MathLibrary.get_forward_vector(comp.get_socket_rotation(n)))
   d=dict(case=index,site=site,name=n,positionCm=pos,direction=direction,positionErrorCm=distance(pos,expected['positionCm']),directionErrorDegrees=angle(direction,expected['directionUE']))
   ck(str(index)+'/'+n+' full actual native parent chain',d['positionErrorCm']<=.01 and d['directionErrorDegrees']<=.01,d);R['poses'].append(d)
 R['completed']=True
except BaseException as ex:R.update(error=str(ex),traceback=traceback.format_exc())
finally:
 R['passed']=R['completed'] and all(x['passed'] for x in R['checks']);(ROOT/('main251-'+PH+'-result.json')).write_text(json.dumps(R,ensure_ascii=False,indent=2),'utf-8')
print('MAIN251 '+PH+' '+str(R['passed']))
if not R['completed']:raise RuntimeError(R.get('error'))
