# ART-GP-011 (Claude): renders of the kit / locker candidate, executed at the end of sp_build.py (same scene). Each view has one fixed camera
# and one light rig; between the frames of a view only the two kits are shown, hidden or moved.
#   stand   the captain's eye (165 cm) in front of the locker, the bench to the left as the scale reference: 2/2, taking, 1/2, 0/2
#   slots   both slots face-on at chest height: 2/2, 1/2, 0/2 (full slot against empty slot)
#   side    the locker's right side, the pick-out path in profile: stored, pulled clear
#   kit / locker   product views without the bench for the parts sheet
# The upper slot (index 1) is the one taken first. Overlay points (slot origins, pick path, clearance corners) are projected here and
# drawn by sp_sheets.py; the renders carry no marks. Suns only: Cycles treats 1 BU as 1 m, so lamps with falloff would need huge powers.
import os, math
from bpy_extras.object_utils import world_to_camera_view
for n in ('Zone0', 'Zone1'): bpy.data.objects[n].hide_render = True
DIR = (W_L.to_3x3() @ B((1, 0, 0))).normalized()                                 # pick-out direction in the author frame
def kit_at(i, lift=0.0, pull=0.0, show=True):
    o = Vector(SLOTS[i]['kitOriginLocal']) + Vector((pull, 0.0, lift)); KITS[i].matrix_world = W_L @ Matrix.Translation(B(o)); KITS[i].hide_render = not show
STATES = {'2of2': lambda: (kit_at(0), kit_at(1)), 'taking': lambda: (kit_at(0), kit_at(1, PICK['liftCm'], 30.0)),
          '1of2': lambda: (kit_at(0), kit_at(1, show=False)), '0of2': lambda: (kit_at(0, show=False), kit_at(1, show=False)),
          'pulled': lambda: (kit_at(0), kit_at(1, PICK['liftCm'], PICK['pullCm']))}
wld = SC.world or bpy.data.worlds.new('SP_world'); SC.world = wld; wld.use_nodes = True
wld.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.058, 0.066, 1); wld.node_tree.nodes['Background'].inputs[1].default_value = 1.0
for name, d, energy, ang in (('Key', (0.62, -0.42, -0.66), 2.1, 6), ('Fill', (0.45, 0.62, -0.64), 0.7, 25), ('Top', (0.12, -0.05, -1.0), 0.8, 12)):
    dl = bpy.data.lights.new('SP_' + name, 'SUN'); dl.energy = energy; dl.angle = math.radians(ang)
    lo = bpy.data.objects.new('SP_' + name, dl); lo.rotation_euler = Vector(d).normalized().to_track_quat('-Z', 'Y').to_euler(); SC.collection.objects.link(lo)
pm = bpy.data.materials.new('SP_studio_floor'); pm.use_nodes = True; pm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.09, 0.10, 0.11, 1)
pme = bpy.data.meshes.new('SP_studio_floor'); pme.from_pydata([(-400, -500, -0.08), (400, -500, -0.08), (400, 300, -0.08), (-400, 300, -0.08)], [], [(0, 1, 2, 3)]); pme.materials.append(pm)
FL = bpy.data.objects.new('SP_studio_floor', pme); SC.collection.objects.link(FL)
cam = bpy.data.objects.new('SP_cam', bpy.data.cameras.new('SP_cam')); SC.collection.objects.link(cam); SC.camera = cam; cam.data.clip_start = 1.0; cam.data.clip_end = 1.0e5
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.film_transparent = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'; SC.render.image_settings.file_format = 'PNG'
LKO = Vector(PLACE['origin'])
CAMS = {'stand': ((-150.0, -22.0, 165.0), (38.0, -82.0, 52.0), 62.0), 'slots': ((-110.0, -98.0, 135.0), (37.0, -111.0, 91.0), 46.0),
        'side': ((-40.0, -330.0, 110.0), (5.0, -111.0, 75.0), 46.0),
        'kit': ((78.0, -58.0, 52.0), (2.0, 0.0, 6.0), 34.0), 'kit-back': ((-74.0, 60.0, 50.0), (-1.0, 0.0, 6.0), 34.0),
        'locker': ((-150.0, -20.0, 170.0), (36.0, -111.0, 58.0), 52.0)}
SHOTS = [('stand', s, False) for s in ('2of2', 'taking', '1of2', '0of2')] + [('slots', s, False) for s in ('2of2', '1of2', '0of2')] + \
        [('side', s, False) for s in ('2of2', 'pulled')] + [('locker', '1of2', True)]
def project(p):
    v = world_to_camera_view(SC, cam, Vector(p)); return [round(v.x * SC.render.resolution_x, 1), round((1.0 - v.y) * SC.render.resolution_y, 1), round(v.z, 2)]
def overlay():
    R = {'lockerOrigin': project(LKO), 'slots': []}
    for s, z in zip(SLOTS, ZONES):
        o = local_to_author(s['kitOriginLocal']); e = o + DIR * PICK['pullCm'] + Vector((0, 0, PICK['liftCm']))
        lo, hi = z['authorMin'], z['authorMax']
        R['slots'].append({'index': s['index'], 'origin': project(o), 'lifted': project(o + Vector((0, 0, PICK['liftCm']))), 'pullEnd': project(e),
                           'zone': [project((x, y, zz)) for zz in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]})
    return R
PREVIEW = 'preview' in argv[2:]                                                   # framing check: 8 samples, half size, renders-preview/
if PREVIEW: SC.cycles.samples = 8; SC.render.resolution_percentage = 50
RDIR = os.path.join(WORK, 'renders-preview' if PREVIEW else 'renders'); os.makedirs(RDIR, exist_ok=True); REND = []
def shot(view, state, studio):
    COL.hide_render = studio; FL.hide_render = not studio
    STATES[state](); e, l, fov = CAMS[view]; cam.location = e; cam.rotation_euler = (Vector(l) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
    bpy.context.view_layer.update()
    path = os.path.join(RDIR, '%s-%s.png' % (view, state)); SC.render.filepath = path; bpy.ops.render.render(write_still=True)
    REND.append({'view': view, 'state': state, 'bench': not studio, 'file': os.path.basename(path), 'overlay': overlay(),
                 'kitsShown': [not k.hide_render for k in KITS]}); print('SP_RENDER', view, state, flush=True)
for v, s, st in SHOTS: shot(v, s, st)
# the kit alone at the author origin (its own pivot), no locker, no bench
for o in (LK, *KITS): o.hide_render = True
KIT.hide_render = False; KIT.hide_viewport = False
for v in ('kit', 'kit-back'):
    COL.hide_render = True; FL.hide_render = False; e, l, fov = CAMS[v]; cam.location = e; cam.rotation_euler = (Vector(l) - Vector(e)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
    path = os.path.join(RDIR, '%s.png' % v); SC.render.filepath = path; bpy.ops.render.render(write_still=True)
    REND.append({'view': v, 'state': 'product', 'bench': False, 'file': os.path.basename(path)}); print('SP_RENDER', v, flush=True)
REP['renders'] = REND; REP['cameras'] = CAMS; REP['renderSettings'] = {'engine': 'Cycles CPU', 'samples': 48, 'denoiser': 'OIDN', 'view': 'AgX Base Contrast', 'size': [1280, 720]}
json.dump(REP, open(os.path.join(WORK, 'data', 'kit.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('SP_RENDER_OK', flush=True)
