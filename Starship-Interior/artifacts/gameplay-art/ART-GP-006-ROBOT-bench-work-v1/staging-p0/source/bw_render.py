# ART-GP-006-ROBOT-bench-work (Claude): keyframes of the two short samples, executed at the end of bw_build.py (same scene, same actions).
#   side  from the robot's right (the arm side), wheels to sensor head in frame: the whole reach and the 0.2 cm stop along +X in profile.
#   rear  behind and right of the robot, above: chassis, arm and housing together, as Codex will check it from behind.
#   close a narrow side view on the contact for the hold (normal) and the turn-back peak (takeover).
# LOD0 only in the picture (LOD1 / LOD2 / grey reference hidden); linked reference meshes keep their own (default) surface.
# Render-only look (after the author blend is saved, so nothing here goes into it): the delivered P1 texture set on LOD0 and the P1 board
# light rig, exactly as ART-GP-006-ROBOT-engineer-v1/source-p1/r006p1_render.py (BaseColor sRGB, ORM G roughness / B metallic, DirectX normal).
import os, math
CAMS = {'side': ((24.0, -360.0, 100.0), (28.0, -12.0, 92.0), 56.0), 'rear': ((-270.0, -200.0, 215.0), (20.0, -12.0, 92.0), 50.0),
        'close': ((44.0, -72.0, 136.0), (49.0, -21.0, 123.0), 20.0)}
for o in bpy.data.objects:
    if o.name in ('SK_RobotA_LOD1', 'SK_RobotA_LOD2', 'SK_RobotA_GreyRef'): o.hide_render = True
TEX = os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), 'textures') if os.path.isdir(os.path.join(os.path.dirname(os.path.dirname(bpy.data.filepath)), 'textures')) else \
    os.path.join(os.path.dirname(REP['robotSource']), '..', 'textures')
def img(name, srgb):
    im = bpy.data.images.load(os.path.join(TEX, name)); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im
pm = bpy.data.materials.new('BW_P1_PBR'); pm.use_nodes = True; nt = pm.node_tree; nt.nodes.clear(); Lk = nt.links.new
o_ = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); Lk(bs.outputs[0], o_.inputs['Surface'])
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'; tb, to, tn = [nt.nodes.new('ShaderNodeTexImage') for _ in range(3)]
tb.image = img('T_RobotA_BaseColor.png', True); to.image = img('T_RobotA_ORM.png', False); tn.image = img('T_RobotA_Normal.png', False)
for tx in (tb, to, tn): Lk(uvn.outputs['UV'], tx.inputs['Vector']); tx.interpolation = 'Cubic'
sp_ = nt.nodes.new('ShaderNodeSeparateColor'); Lk(to.outputs['Color'], sp_.inputs['Color'])
Lk(tb.outputs['Color'], bs.inputs['Base Color']); Lk(sp_.outputs['Green'], bs.inputs['Roughness']); Lk(sp_.outputs['Blue'], bs.inputs['Metallic'])
sn = nt.nodes.new('ShaderNodeSeparateColor'); Lk(tn.outputs['Color'], sn.inputs['Color'])
iv = nt.nodes.new('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1.0; Lk(sn.outputs['Green'], iv.inputs[1])
cn = nt.nodes.new('ShaderNodeCombineColor'); Lk(sn.outputs['Red'], cn.inputs['Red']); Lk(iv.outputs[0], cn.inputs['Green']); Lk(sn.outputs['Blue'], cn.inputs['Blue'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; Lk(cn.outputs['Color'], nm.inputs['Color']); Lk(nm.outputs['Normal'], bs.inputs['Normal'])
LOD['LOD0'].data.materials.clear(); LOD['LOD0'].data.materials.append(pm); LOD['LOD0'].data.materials.append(pm)
wld = SC.world or bpy.data.worlds.new('BW_world'); SC.world = wld; wld.use_nodes = True
wld.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.058, 0.066, 1); wld.node_tree.nodes['Background'].inputs[1].default_value = 1.0
for name, rot, energy, ang in (('Key', (52, 0, 128), 3.4, 5), ('Fill', (68, 0, 32), 0.9, 25), ('Rim', (58, 0, -100), 2.0, 6)):
    dl = bpy.data.lights.new('BW_' + name, 'SUN'); dl.energy = energy; dl.angle = math.radians(ang)
    lo = bpy.data.objects.new('BW_' + name, dl); lo.rotation_euler = [math.radians(a) for a in rot]; SC.collection.objects.link(lo)
cam = bpy.data.objects.new('BW_cam', bpy.data.cameras.new('BW_cam')); SC.collection.objects.link(cam); SC.camera = cam; cam.data.clip_start = 1.0; cam.data.clip_end = 1.0e5
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 40; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.film_transparent = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'; SC.render.image_settings.file_format = 'PNG'
ev_n, ev_t = CLIPS['normal'][1], CLIPS['takeover'][1]
mid_t = (ev_t['interrupt'] + ev_t['armIn']) // 2
peak_t = max(range(ev_t['interrupt'], ev_t['armIn']), key=lambda f: CLIPS['takeover'][0][f]['W'])
# the frames rendered for this package (MAIN327 asks to keep them); the exact MAIN327 mark frames are tabled in bench-work.md
KF = {'normal': [('k1-settled', ev_n['settled']), ('k2-waiting', ev_n['observeDone'] + 30), ('k3-extending', ev_n['workStart'] + 38), ('k4-contact', ev_n['contact'] + 30),
                 ('k5-stowed', ev_n['movable']), ('k6-leaving', ev_n['movable'] + 24)],
      'takeover': [('t1-interrupt', ev_t['interrupt']), ('t2-turn', peak_t), ('t3-retracting', mid_t), ('t4-stowed', ev_t['movable']), ('t5-leaving', ev_t['movable'] + 24)]}
CLOSE = [('normal', 'k4-contact'), ('takeover', 't2-turn')]
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True); REND = []
for kind, frames in KF.items():
    ARM.animation_data.action = ACTS[kind]
    if ACTS[kind].slots: ARM.animation_data.action_slot = ACTS[kind].slots[0]
    for label, f in frames:
        SC.frame_set(f)
        views = ['side', 'rear'] + (['close'] if (kind, label) in CLOSE else [])
        for v in views:
            e, l, fov = CAMS[v]; cam.location = e; cam.rotation_euler = (Vector(l) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
            path = os.path.join(WORK, 'renders', '%s-%s-%s.png' % (kind, label, v)); SC.render.filepath = path; bpy.ops.render.render(write_still=True)
            m = MEAS[kind][f]; REND.append({'clip': kind, 'label': label, 'view': v, 'frame': f, 'phase': m['phase'], 'W': m['W'], 'M': m['M'], 'probeCm': m['probe'], 'file': os.path.basename(path)})
            print('BW_RENDER', kind, label, v, f, flush=True)
REP['renders'] = REND; REP['cameras'] = CAMS
json.dump(REP, open(os.path.join(WORK, 'data', 'bench-work.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('BW_RENDER_OK', flush=True)
