"""Technical conversion of the protected Unity snapshot; no new ship art."""
import bpy, json, itertools, sys
from pathlib import Path
from mathutils import Matrix, Vector
import numpy as np

LAB=Path(__file__).resolve().parents[1]
WORLD='--runtime-world' in sys.argv
CARGO='--runtime-cargo' in sys.argv
CABIN='--runtime-cabin' in sys.argv
DATA=LAB/'SourceData/RuntimeCabin' if CABIN else LAB/'SourceData/RuntimeCargo' if CARGO else LAB/'SourceData/RuntimeWorld' if WORLD else LAB/'SourceData'
if CABIN and ((DATA/'import-manifest.json').exists() or (LAB/'Content/Wayfarer/Runtime/Cabin').exists()):
    raise RuntimeError('Cabin conversion/install already exists; preserve source and assets.')
if CARGO and ((DATA/'import-manifest.json').exists() or (LAB/'Content/Wayfarer/Runtime/Cargo').exists()):
    raise RuntimeError('Cargo conversion/install already exists; preserve source and assets.')
if WORLD and ((DATA/'import-manifest.json').exists() or (LAB/'Content/Wayfarer/Runtime/World').exists()):
    raise RuntimeError('World conversion/install already exists; preserve source and assets.')
if not WORLD and not CARGO and not CABIN and any((LAB/'Content/Wayfarer/Maps'/name).exists() for name in ('KestrelLab.umap','WayfarerPlay.umap')):
    raise RuntimeError('Installed comparison exists; refuse to regenerate its source snapshot.')
OUT=DATA/'FBX'
OUT.mkdir(exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1.0

def export(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',global_scale=1,apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_UNITS',bake_space_transform=False,
        use_mesh_modifiers=True,mesh_smooth_type='OFF',use_tspace=True,
        add_leaf_bones=False,bake_anim=False,path_mode='AUTO')

cal=LAB/'Automation/Evidence/coordinate-calibration.json'
if not cal.exists():
    objects=[]
    for name,loc in [('c0',(0,0,0)),('cx',(1,0,0)),('cy',(0,1,0)),('cz',(0,0,1))]:
        bpy.ops.mesh.primitive_cube_add(size=.1,location=loc)
        o=bpy.context.object;o.name=name
        bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
        objects.append(o)
    export(OUT/'calibration.fbx',objects)
    print('WAYFARER_CALIBRATION_EXPORTED')
else:
    # Calibration describes the actual installed FBX importer's axis/unit mapping.
    b_to_u=np.array(json.loads(cal.read_text())['blender_to_unreal'],dtype=float)
    inv=np.linalg.inv(b_to_u)
    unity_to_u=np.array([[0,0,100],[100,0,0],[0,100,0]],dtype=float)
    unity_to_b=inv@unity_to_u
    source=json.loads((DATA/'ship.json').read_text(encoding='utf-8'))
    parts={p['id']:p for p in source['parts']}
    meshes={}
    materials={m['id']:bpy.data.materials.new(m['id']) for m in source['materials']}
    manifest={'version':'MAIN-124','parts':[],'colliders':[],'labels':[], 'materials':source['materials'], 'lights':source['lights'],'axes':b_to_u.tolist()}
    pending=[];chunk=0
    def flush():
        global chunk
        if not pending:return
        file='batch_%03d.fbx'%chunk
        export(OUT/file,[o for o,rec in pending])
        for o,rec in pending:
            rec['fbx']=file
            bpy.data.objects.remove(o,do_unlink=True)
        pending.clear();chunk+=1
    def arr(v):return np.array([v['x'],v['y'],v.get('z',0)],float)
    def emit(name,vertices,faces,normals,uv,slots,slot_indices,p,kind,extra=None):
        mat=np.array(p['matrix']).reshape(4,4)
        origin=mat[:3,3]
        local=(np.array(vertices)@mat[:3,:3].T)@unity_to_b.T
        # World-space orientation baked into mesh, source pivot retained as actor location.
        fs=np.array(faces,dtype=int)
        if len(normals)!=len(vertices):
            normals=np.zeros((len(vertices),3));vv=np.array(vertices)
            # Unity's triangle convention; collision-only meshes may omit normals.
            # Source MeshCollider triangles are physically outward. Their lack
            # of render normals must not invert a walkable collision surface.
            face_normals=np.cross(vv[fs[:,1]]-vv[fs[:,0]],vv[fs[:,2]]-vv[fs[:,0]])*(1 if kind=='collision' else -1)
            for corner in range(3):np.add.at(normals,fs[:,corner],face_normals)
            norms=np.linalg.norm(normals,axis=1)
            normals=normals/np.maximum(norms[:,None],1e-12)
        normal_matrix=np.linalg.inv(mat[:3,:3]).T
        bn=(np.array(normals)@normal_matrix.T)@np.linalg.inv(unity_to_b)
        lens=np.linalg.norm(bn,axis=1);bn=bn/np.maximum(lens[:,None],1e-12)
        if len(fs):
            cross=np.cross(local[fs[:,1]]-local[fs[:,0]],local[fs[:,2]]-local[fs[:,0]])
            dots=np.sum(cross*bn[fs].mean(axis=1),axis=1)
            flip=dots<0
            fs[flip]=fs[flip][:,[0,2,1]]
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(local.tolist(),[],fs.tolist());mesh.update()
        for slot in slots:mesh.materials.append(materials[slot])
        for poly,idx in zip(mesh.polygons,slot_indices):poly.material_index=min(idx,max(0,len(slots)-1));poly.use_smooth=True
        if len(uv)==len(local):
            layer=mesh.uv_layers.new(name='UVMap')
            for loop in mesh.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
        else:mesh.uv_layers.new(name='UVMap')
        # Retain original object-space industrial projection despite baked orientation.
        projected=mesh.uv_layers.new(name='SourceProjection')
        for loop in mesh.loops:
            v=vertices[loop.vertex_index];n=np.abs(normals[loop.vertex_index])
            pair=(2,1) if n[0]>n[1] and n[0]>n[2] else ((0,1) if n[2]>n[1] else (0,2))
            projected.data[loop.index].uv=(v[pair[0]],v[pair[1]])
        if len(bn)==len(local):mesh.normals_split_custom_set_from_vertices(bn.tolist())
        o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
        desired=np.array(vertices)@mat[:3,:3].T+origin
        ue=desired@unity_to_u.T
        rec={'id':name,'sourceId':p.get('sourceId',''),'name':p['name'],'sourcePath':p['path'],
             'kind':kind,'origin':(unity_to_u@origin).tolist(),'boundsMin':ue.min(axis=0).tolist(),'boundsMax':ue.max(axis=0).tolist(),
             'triangles':len(faces),'slots':slots,'shadow':p.get('shadow',False)}
        if extra:rec.update(extra)
        manifest[{'visual':'parts','collision':'colliders','label':'labels'}[kind]].append(rec)
        pending.append((o,rec))
        if len(pending)>=100:flush()
    def load_mesh(mid):
        if mid not in meshes:meshes[mid]=json.loads((DATA/'Meshes'/f'{mid}.json').read_text())
        d=meshes[mid];faces=[];indices=[]
        for i,sub in enumerate(d['submeshes']):
            fs=np.array(sub['triangles']).reshape(-1,3).tolist();faces+=fs;indices +=[i]*len(fs)
        return [arr(v) for v in d['vertices']],faces,[arr(n) for n in d['normals']],[[q['x'],q['y']] for q in d['uv']],indices
    for p in source['parts']:
        if not (p['visible'] and p.get('mesh')):continue
        vs,fs,ns,uv,mi=load_mesh(p['mesh'])
        emit(p['id'],vs,fs,ns,uv,p['materials'],mi,p,'visual')
    # Bake static label glyphs with the original CJK font and measured TextMesh bounds.
    font=bpy.data.fonts.load(str(DATA/'NotoSansSC.ttf'))
    for label in source['labels']:
        p=parts[label['id']]
        curve=bpy.data.curves.new('glyphs','FONT');curve.body=label['text'];curve.font=font
        curve.align_x=['LEFT','CENTER','RIGHT'][label['alignment']];curve.size=1;curve.space_line=label['lineSpacing'];curve.resolution_u=6
        o=bpy.data.objects.new('glyphs',curve);bpy.context.collection.objects.link(o)
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        bpy.ops.object.convert(target='MESH');mesh=o.data
        mesh.calc_loop_triangles()
        vs=np.array([v.co[:] for v in mesh.vertices]);fs=[tuple(t.vertices) for t in mesh.loop_triangles]
        if len(vs)==0:raise RuntimeError('Empty label '+label['id'])
        lo=vs.min(axis=0);span=vs.max(axis=0)-lo
        target=arr(label['boundsSize']);center=arr(label['boundsCenter'])
        for axis in (0,1):
            if span[axis]>1e-9:vs[:,axis]=(vs[:,axis]-lo[axis])/span[axis]*target[axis]+center[axis]-target[axis]/2
        vs[:,2]=0
        bpy.data.objects.remove(o,do_unlink=True)
        mid='label_'+label['id'];materials[mid]=bpy.data.materials.new(mid)
        manifest['materials'].append({'id':mid,'name':label['text'][:35],'shader':'StaticLabel','color':label['color'],'emission':label['color'],'metallic':0,'roughness':.8,'transparent':False,'twoSided':False,'textures':[]})
        # Unity TextMesh front is local -Z. Raster text cannot show through its back.
        emit('text_'+label['id'],vs,fs,[[0,0,-1]]*len(vs),[],[mid],[0]*len(fs),p,'label',{'text':label['text']})
    boxfaces=[(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]
    for c in source['colliders']:
        p=parts[c['node']]
        if c['type']=='MeshCollider':vs,fs,ns,uv,mi=load_mesh(c['mesh'])
        elif c['type']=='BoxCollider':
            center=arr(c['center']);size=arr(c['size']);signs=np.array(list(itertools.product([-1,1],repeat=3)))
            vs=center+signs*size/2;fs=boxfaces;ns=signs/np.sqrt(3);uv=[];mi=[0]*len(fs)
        else:raise RuntimeError('Unhandled collision '+c['type'])
        emit(c['id'],vs,fs,ns,uv,[],mi,p,'collision',{'trigger':c['trigger'],'sourceType':c['type'],'sourceNode':c['node']})
    flush()
    (DATA/'import-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print('WAYFARER_CONVERTED', {k:len(manifest[k]) for k in ['parts','labels','colliders','materials','lights']})
