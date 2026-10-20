"""MAIN-096. Run with Blender --background --factory-startup --disable-autoexec.
Editable original sample, from the current prefab snapshot. Never reads player data.
Coordinates in this file are Unity metres; B converts to Blender Z-up.
"""
import bpy, bmesh, json, math, sys
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'ArtSource' / 'Corridor'
ASSET = ROOT / 'Assets/Wayfarer/Art/Corridor'
EVIDENCE = ROOT.parent / 'Starship-Interior/artifacts/blender-corridor-v96'
for p in (OUT, ASSET, EVIDENCE): p.mkdir(parents=True, exist_ok=True)
snap = json.loads((ROOT/'Automation/CorridorSample/before.json').read_text(encoding='utf-8'))
fixture_path=ROOT/'Automation/CorridorSample/fixtures.json'
if fixture_path.exists():
 fixtures=json.loads(fixture_path.read_text(encoding='utf-8'))
 snap['surfaces']+=fixtures['surfaces'];snap['labels']+=fixtures['labels']
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=24
scene.cycles.use_denoising=True; scene.render.threads_mode='FIXED'; scene.render.threads=6
scene.render.resolution_x=1440; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.world.color=(.08,.08,.08)
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=-.35
scene.render.image_settings.file_format='PNG'
def coll(name):
 c=bpy.data.collections.new(name); scene.collection.children.link(c); return c
context=coll('01 Existing ship - reference only'); model=coll('02 Corridor - export'); signs=coll('03 Signage - preview only'); lighting=coll('04 Lighting study - CPU approximation')
def B(v):
 if isinstance(v,dict):v=[v[k] for k in 'xyz']
 return Vector((v[0],v[2],v[1]))
def move(o,c):
 for old in list(o.users_collection):old.objects.unlink(o)
 c.objects.link(o)
def mat(name,col,metal,rough,grain=False,emit=0):
 m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 if emit:p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=emit
 if grain:
  n=m.node_tree.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=180;n.inputs['Detail'].default_value=2
  bump=m.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.10;bump.inputs['Distance'].default_value=.00035
  m.node_tree.links.new(n.outputs['Fac'],bump.inputs['Height']);m.node_tree.links.new(bump.outputs['Normal'],p.inputs['Normal'])
 return m
palette={
 'CeramicPaint':mat('CeramicPaint',(.29,.34,.35),.05,.59,True),
 'PetrolPaint':mat('PetrolPaint',(.075,.125,.145),.06,.53,True),
 'FrameMetal':mat('FrameMetal',(.14,.18,.19),.78,.41,True),
 'DeckGrip':mat('DeckGrip',(.07,.09,.10),.14,.82,True),
 'Seals':mat('Seals',(.018,.025,.028),0,.90),
 'SafetyOchre':mat('SafetyOchre',(.56,.34,.10),.03,.64,True),
 'LightDiffuser':mat('LightDiffuser',(.83,.88,.83),0,.42,False,2),
}
materials=[]; source={}; originals={}
for s in snap['surfaces']:
 vs=[B(v) for v in s['vertices']];tr=s['triangles'];faces=[tuple(reversed(tr[i:i+3])) for i in range(0,len(tr),3)]
 mesh=bpy.data.meshes.new(s['id']);mesh.from_pydata(vs,[],faces);mesh.update()
 o=bpy.data.objects.new(s['id']+' '+s['path'],mesh);context.objects.link(o)
 color=tuple(s['color'][k] for k in 'rgb');em=max(s['emission'][k] for k in 'rgb')
 key=(color,round(s['metal'],3),round(s['rough'],3),round(em,2))
 if key not in [a[0] for a in materials]:materials.append((key,mat('Existing '+str(len(materials)),color,s['metal'],max(.25,s['rough']),False,min(em,3))))
 mesh.materials.append(next(m for k,m in materials if k==key))
 originals[s['id']]=o;source[s['id']]=s

replaced=[];exported=[]
def box(name,lo,hi,material,bevel=.006):
 # Bevels stay inside the authored envelope, retaining collision boundaries.
 center=[(a+b)/2 for a,b in zip(lo,hi)];size=[b-a for a,b in zip(lo,hi)]
 bpy.ops.mesh.primitive_cube_add(size=1,location=B(center));o=bpy.context.object;o.name=name;move(o,model)
 o.dimensions=(size[0],size[2],size[1]);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(palette[material]);
 if bevel:
  mod=o.modifiers.new('Machined edge - editable','BEVEL');mod.width=min(bevel,min(size)*.28);mod.segments=2
  mod=o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL');mod.keep_sharp=True;mod.weight=30
 exported.append(o);return o
def bounds(s):return ([min(v[k] for v in s['vertices']) for k in 'xyz'],[max(v[k] for v in s['vertices']) for k in 'xyz'])
def replace(i,material,bevel):
 id='n'+str(i).zfill(5);lo,hi=bounds(source[id]);box('Replaces_'+id,lo,hi,material,bevel);replaced.append(id)

# Four broad wall leaves with a functional dark lower service band, not bolted greebles.
for i in (1072,1077):
 id='n'+str(i).zfill(5);lo,hi=bounds(source[id]);replaced.append(id)
 box('Bulkhead_'+id+'_base',lo,hi,'Seals',.009)
 # Same footprint, front/back paint inserts. Do not narrow the clear doorway.
 for side in (-1,1):
  a=lo.copy();b=hi.copy();a[0]+=.012;b[0]-=.012
  a[2],b[2]=(lo[2]-.002,lo[2]+.014) if side<0 else (hi[2]-.014,hi[2]+.002)
  a[1]=.025;b[1]=.56;box('Kickplate_'+id+str(side),a,b,'FrameMetal',.004)
  a=a.copy();b=b.copy();a[1]=.574;b[1]=2.48;box('Formed_panel_'+id+str(side),a,b,'CeramicPaint',.008)
  a=a.copy();b=b.copy();a[1]=2.494;b[1]=2.68;box('Header_band_'+id+str(side),a,b,'PetrolPaint',.005)
for i in (1075,1080,1082):replace(i,'FrameMetal',.012)
replace(1085,'FrameMetal',.004)
# Floor panels at exactly the original finished-floor height, with broad non-slip insets.
for i in range(769,781):
 id='n'+str(i).zfill(5);lo,hi=bounds(source[id]);replaced.append(id)
 box('Deck_'+id,lo,hi,'FrameMetal',.003)
 a=lo.copy();b=hi.copy();a[0]+=.045;b[0]-=.045;a[2]+=.045;b[2]-=.045;a[1]=hi[1]-.004;b[1]=hi[1]+.0007
 box('Grip_'+id,a,b,'DeckGrip',.001)
# Suspended liner: formed soffit transitions at the edges; luminous panels kept in place.
for i in (959,975):
 id='n'+str(i).zfill(5);lo,hi=bounds(source[id]);replaced.append(id)
 box('Ceiling_'+id,lo,hi,'PetrolPaint',.012)
 for side in (-1,1):
  x0,x1=(-2.73,-.89) if side<0 else (.89,2.73)
  box('Soffit_'+id+str(side),(x0,2.876,lo[2]+.06),(x1,2.902,hi[2]-.06),'CeramicPaint',.007)
# Low reflectivity paint on the old longitudinal guide strips replaces neon-like yellow.
for i in (880,942):replace(i,'SafetyOchre',.001)
# A readable front and rear sign, sharing one structural header. No reversed back faces.
for z in (-2.128,-1.872):
 box('Sign_backing_'+str(z),(-.81,2.523,z-.006),(.81,2.777,z+.006),'PetrolPaint',.004)

# Calibration empties prove imported axes and metre scale without relying on FBX defaults.
for name,pos in [('Origin',(0,0,0)),('AxisX',(1,0,0)),('AxisY',(0,1,0)),('AxisZ',(0,0,1))]:
 o=bpy.data.objects.new('Calibration_'+name,None);model.objects.link(o);o.location=B(pos);exported.append(o)
font=bpy.data.fonts.load(str(ROOT/'Assets/Wayfarer/Fonts/NotoSansSC.ttf'))
textmat=mat('Readable signage',(.67,.82,.79),0,.7,False,.5)
def text(name,body,pos,right,up,size):
 d=bpy.data.curves.new(name,'FONT');d.body=body;d.font=font;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.space_line=1.15
 o=bpy.data.objects.new(name,d);signs.objects.link(o);d.materials.append(textmat)
 r=B(right).normalized();u=B(up).normalized();n=r.cross(u);o.matrix_world=Matrix(((r.x,u.x,n.x,0),(r.y,u.y,n.y,0),(r.z,u.z,n.z,0),(0,0,0,1)));o.location=B(pos);return o
for l in snap['labels']:
 if l['id']=='n00000':continue
 text(l['id'],l['text'],l['position'],l['right'],l['up'],l['size']*6.4)
# The cargo-side sign is an actual readable opposite face, not a mirrored duplicate.
rear=text('Cargo reverse face corrected','02  生活区 / HABITAT', (0,2.65,-2.138),(1,0,0),(0,1,0),.16)
rear.hide_render=True
for l in snap['lamps']:
 d=bpy.data.lights.new(l['id'],'POINT');d.energy=l['energy']*90;d.color=tuple(l['color'][k] for k in 'rgb');d.shadow_soft_size=.23
 o=bpy.data.objects.new(l['id'],d);lighting.objects.link(o);o.location=B(l['position'])
# Camera looks from cargo toward the same habitat doorway as the user screenshot.
cam=bpy.data.cameras.new('Comparison camera');o=bpy.data.objects.new('Comparison camera',cam);scene.collection.objects.link(o);scene.camera=o
o.location=B((-.30,1.68,-4.32));target=B((.2,1.55,.75));o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler();cam.lens=23;cam.clip_start=.04

def visibility(after):
 model.hide_render=not after
 model.hide_viewport=not after
 for id in replaced:
  originals[id].hide_render=after;originals[id].hide_set(after)
 rear.hide_render=not after
 # Old label faces are not double-sided in Cycles; baseline is a geometry/light preview,
 # not a recreation of the broken Unity GUI/Text shader.
 for obj in lighting.objects:
  if obj.name in ('n00974','n00990'):obj.data.energy=(.86 if after else next(l['energy'] for l in snap['lamps'] if l['id']==obj.name))*90
visibility(True)
bpy.ops.object.select_all(action='DESELECT')
for obj in exported:obj.select_set(True)
bpy.context.view_layer.objects.active=exported[0]
if '--preview-only' not in sys.argv:
 bpy.ops.export_scene.fbx(filepath=str(ASSET/'CorridorSample.fbx'),use_selection=True,object_types={'MESH','EMPTY'},use_mesh_modifiers=True,add_leaf_bones=False,axis_forward='-Z',axis_up='Y',bake_anim=False)
manifest={'sourceHash':snap['hash'],'replaced':replaced,'materials':[{'name':n,'color':list(m.diffuse_color),'metallic':m.node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value,'roughness':m.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value} for n,m in palette.items()],'boundsUnity':[[-3.5,-.01,-9.35],[3.5,3.02,5.35]],'preview':'Blender Cycles CPU; current prefab geometry, approximate original materials/lights; not Unity GPU'}
if '--preview-only' not in sys.argv:(ASSET/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.color_type='MATERIAL'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'CorridorSample.blend'),compress=True)
if '--no-render' not in sys.argv:
 for after in (False,True):
  visibility(after);scene.render.filepath=str(EVIDENCE/('after.png' if after else 'before.png'));bpy.ops.render.render(write_still=True)
visibility(True)
print('WAYFARER_CORRIDOR_COMPLETE '+json.dumps({'replaced':len(replaced),'objects':len(exported),'blend':str(OUT/'CorridorSample.blend')}))
