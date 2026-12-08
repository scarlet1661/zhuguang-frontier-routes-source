from pathlib import Path
import unreal as U,os,json,traceback,math
R=Path(U.Paths.project_dir()).resolve();assert os.environ.get('WAYFARER_P2_FIXED')=='MAIN223'
assert json.loads((R/'p2-marker.json').read_text())['task']=='MAIN223-P2'
P=json.loads((R/'Input/plan.json').read_text('utf-8'));BASE='/Game/InterceptorP2';EA=U.EditorAssetLibrary;AT=U.AssetToolsHelpers.get_asset_tools();ME=U.MaterialEditingLibrary;SM=U.get_default_object(U.StaticMeshEditorSubsystem)
reload=(R/'import-result.json').exists();phase='reload' if reload else 'import';out=dict(task='MAIN223-P2',phase=phase,checks=[],meshes=[],assembly=[],completed=False,gpu=False,installed=False)
def ck(n,b,d=None):out['checks'].append(dict(name=n,passed=bool(b),detail=d))
def save(a):assert EA.save_loaded_asset(a,False)
def arr(v):return [v.x,v.y,v.z]
try:
 textures={}
 for s in P['textures']:
  name=Path(s['file']).stem;path=BASE+'/Textures/'+name
  if not reload:
   t=U.AssetImportTask();t.filename=str(R/'Input'/s['file']);t.destination_path=BASE+'/Textures';t.destination_name=name;t.automated=True;t.save=False;t.replace_existing=False;AT.import_asset_tasks([t]);assert len(t.imported_object_paths)==1
  a=U.load_asset(path);assert isinstance(a,U.Texture2D)
  compress={'BaseColor':U.TextureCompressionSettings.TC_DEFAULT,'Normal':U.TextureCompressionSettings.TC_NORMALMAP,'ORM':U.TextureCompressionSettings.TC_MASKS,'EmissiveMask':U.TextureCompressionSettings.TC_GRAYSCALE}[s['kind']]
  if not reload:
   a.set_editor_property('srgb',s['kind']=='BaseColor');a.set_editor_property('compression_settings',compress)
   if s['kind']=='Normal':a.set_editor_property('flip_green_channel',False)
   save(a)
  ck(name+' native color and compression',a.get_editor_property('srgb')==(s['kind']=='BaseColor') and a.get_editor_property('compression_settings')==compress)
  if s['kind']=='Normal':ck(name+' DirectX without double green flip',not a.get_editor_property('flip_green_channel'))
  textures[s['kind']]=a
 mats={}
 for name,s in P['bindings']['slots'].items():
  if not reload:
   mat=AT.create_asset(name,BASE+'/Materials',U.Material,U.MaterialFactoryNew());mat.set_editor_property('two_sided',False);mat.set_editor_property('blend_mode',U.BlendMode.BLEND_OPAQUE)
   def tex(kind,typ):
    e=ME.create_material_expression(mat,U.MaterialExpressionTextureSample);e.set_editor_property('texture',textures[kind]);e.set_editor_property('sampler_type',typ);return e
   c=tex('BaseColor',U.MaterialSamplerType.SAMPLERTYPE_COLOR);n=tex('Normal',U.MaterialSamplerType.SAMPLERTYPE_NORMAL);o=tex('ORM',U.MaterialSamplerType.SAMPLERTYPE_MASKS)
   for exp,ch,prop in [(c,'RGB',U.MaterialProperty.MP_BASE_COLOR),(n,'RGB',U.MaterialProperty.MP_NORMAL),(o,'R',U.MaterialProperty.MP_AMBIENT_OCCLUSION),(o,'G',U.MaterialProperty.MP_ROUGHNESS),(o,'B',U.MaterialProperty.MP_METALLIC)]:assert ME.connect_material_property(exp,ch,prop)
   if name=='M_GP007_Exhaust':
    mask=tex('EmissiveMask',U.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE);gain=ME.create_material_expression(mat,U.MaterialExpressionScalarParameter);gain.set_editor_property('parameter_name','EmissiveGain');gain.set_editor_property('default_value',0.)
    color=ME.create_material_expression(mat,U.MaterialExpressionConstant3Vector);color.set_editor_property('constant',U.LinearColor(1,.45,.15,1));a=ME.create_material_expression(mat,U.MaterialExpressionMultiply);b=ME.create_material_expression(mat,U.MaterialExpressionMultiply)
    for x,ch,y,pin in [(mask,'R',a,'A'),(color,'',a,'B'),(a,'',b,'A'),(gain,'',b,'B')]:assert ME.connect_material_expressions(x,ch,y,pin)
    assert ME.connect_material_property(b,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
   ME.recompile_material(mat);save(mat)
  mat=U.load_asset(BASE+'/Materials/'+name);mats[name]=mat;ck(name+' opaque one-sided',not mat.get_editor_property('two_sided') and mat.get_editor_property('blend_mode')==U.BlendMode.BLEND_OPAQUE)
 meshes={}
 for s in P['meshRows']:
  name=Path(s['file']).stem;path=BASE+'/Meshes/'+name
  if s['file'] in meshes:continue
  if not reload:
   opt=U.FbxImportUI()
   for k,v in dict(automated_import_should_detect_type=False,import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,import_animations=False,mesh_type_to_import=U.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
   for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=True,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,transform_vertex_to_absolute=True,remove_degenerates=True,normal_import_method=U.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,import_uniform_scale=1.).items():opt.static_mesh_import_data.set_editor_property(k,v)
   task=U.AssetImportTask();task.filename=str(R/'Input'/s['file']);task.destination_path=BASE+'/Meshes';task.destination_name=name;task.automated=True;task.save=False;task.replace_existing=False;task.options=opt;task.factory=U.FbxFactory();AT.import_asset_tasks([task]);assert len(task.imported_object_paths)==1
  m=U.load_asset(path);assert isinstance(m,U.StaticMesh);names=[str(x.get_editor_property('imported_material_slot_name')) for x in m.static_materials]
  if not reload:
   for i,n in enumerate(names):m.set_material(i,mats[n])
   m.set_editor_property('allow_cpu_access',True);save(m)
  b=m.get_bounds();bounds=[arr(b.origin-b.box_extent),arr(b.origin+b.box_extent)];err=max(abs(a-b) for x,y in zip(bounds,s['boundsCm']) for a,b in zip(x,y))
  ck(name+' unit bounds/count/collision',err<.01 and m.get_num_triangles(0)==s['triangles'] and SM.get_simple_collision_count(m)==0,dict(errorCm=err,triangles=m.get_num_triangles(0)))
  ck(name+' slots mapped by name',set(names)==set(s['slots']) and all(m.get_material(i)==mats[n] for i,n in enumerate(names)),names)
  vertices=[];triangles=[];normals=[];uvs=[];sections=[]
  for i,n in enumerate(names):
   v,t,no,uv,ta=U.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,i);offset=len(vertices);vertices.extend(arr(x) for x in v);triangles.extend(int(x)+offset for x in t);normals.extend(arr(x) for x in no);uvs.extend([x.x,x.y] for x in uv);sections.append(dict(material=n,triangles=len(t)//3))
  ck(name+' imported complete buffers',len(triangles)==s['triangles']*3 and len(vertices)==len(normals)==len(uvs))
  (R/(phase+'-'+name+'-render.json')).write_text(json.dumps(dict(verticesCm=vertices,triangles=triangles,normals=normals,uvs=uvs,sections=sections)),'utf-8');meshes[s['file']]=m;out['meshes'].append(dict(name=name,path=path,triangles=m.get_num_triangles(0),slots=names))
 for key,spec in P['assembly']['components'].items():
  rows=[x for x in P['meshRows'] if x['id']==key];path=BASE+'/Assembly/SM_GP007_'+key
  if not reload:
   m=EA.duplicate_asset(meshes[rows[0]['file']].get_path_name(),path)
   for lod in (1,2):assert SM.set_lod_from_static_mesh(m,lod,meshes[rows[lod]['file']],0,True)==lod
   # Component-specific projected-size thresholds share 45m and 140m switch distances.
   radius=m.get_bounds().sphere_radius;sizes=[1.0,min(.95,2.28*radius/4500),min(.475,2.28*radius/14000)];assert SM.set_lod_screen_sizes(m,sizes)
   for n,mk in P['markers']['markers'].items():
    if mk['component']==key:
     socket=U.new_object(U.StaticMeshSocket,outer=m);socket.set_editor_property('socket_name',n);socket.set_editor_property('relative_location',U.Vector(*mk['localToComponentCm']));socket.set_editor_property('relative_rotation',U.MathLibrary.make_rot_from_x(U.Vector(*mk['forward'])));m.add_socket(socket)
   save(m)
  m=U.load_asset(path);counts=[m.get_num_triangles(i) for i in range(3)];ck(key+' assembled LODs and no collision',counts==[x['triangles'] for x in rows] and SM.get_simple_collision_count(m)==0,counts)
  out['assembly'].append(dict(id=key,path=path,translationCm=rows[0]['translationCm'],screenSizes=list(SM.get_lod_screen_sizes(m)),radiusCm=m.get_bounds().sphere_radius))
 out['completed']=True
except BaseException as ex:out.update(error=str(ex),traceback=traceback.format_exc())
finally:
 out['passed']=out['completed'] and all(x['passed'] for x in out['checks']);(R/(phase+'-result.json')).write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf-8')
print('MAIN223-P2 '+phase+' '+str(out['passed']))
if not out['completed']:raise RuntimeError(out.get('error'))
