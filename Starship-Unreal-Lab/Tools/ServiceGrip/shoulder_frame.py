"""Cargo-facing pressed shoulders of the maintenance bulkhead, in ship centimetres."""
import json

import bpy


def seat_backing(obj, origin_y):
    # Seat the original fixed solids behind the reveal. The workshop-side
    # half and the far ends of the two original wall panels stay in place.
    for v in obj.data.vertices:
        if v.co.x > 0 and abs(origin_y-100*v.co.y) < 140:
            v.co.x *= .045
    obj.data.update()


def contour(post, brow, knee_z, top, post_depth, head_depth):
    half=[(post,.22,post_depth),(post,knee_z,post_depth),(brow,top,head_depth)]
    return half+[(-u,z,d) for u,z,d in reversed(half)]


def make_front(skin,wall_leaf,design):
    # The outside skin, toe, and fastener seats share the released face plane.
    # Each fold runs continuously from one foot across the head to the other.
    # On the main shoulder, depth is proportional to distance from its fold
    # line. This keeps the diagonal cheek planar under either triangulation.
    knee=211.0
    slope=(116.2-94.5)/(255.35-knee)
    cheek=.23*((89.8-116.2)+slope*(252.25-knee))
    profiles=[
        (89.03,89.03,knee,250.03,-13.05,-13.05),
        (89.03,89.03,knee,250.03,-10.8,-10.8),
        (96.48,89.76,knee,252.18,-4.69,cheek-.20),
        (96.8,89.8,knee,252.25,.23*(96.8-116.2),cheek),
        (116.2,94.5,knee,255.35,0,0),
        (133.7,97.3,knee,256.05,0,0),
        (133.88,97.46,knee,256.20,-.28,-.28),
        (134.15,97.72,knee,256.47,-.28,-.28),
        (134.35,97.9,knee,256.65,0,0)]
    rings=[contour(*r) for r in profiles]
    for i,(inner,outer) in enumerate(zip(rings,rings[1:])):
        faces=[(k,k+1,6+k+1,6+k) for k in range(5)]
        # The rolled return catches the existing ceiling light; outer plates
        # share the wall finish. Only the bottom of the joint is dark metal.
        mat=1 if i in (0,1,2,6) else 0
        skin('B folded bulkhead '+str(i),'cargo',inner+outer,faces,[mat]*len(faces))
    left=134.35
    brow,head=97.9,256.65
    for row in (r for r in design['panelSpans'] if r['face']=='cargo'):
        side,span=row['side'],abs(row['yCm'][1])
        wall_leaf('cargo',side,span,True,left)
        def panel(name,yz):
            skin(name,'cargo',[(side*u,z,0) for u,z in yz],
                 [tuple(range(len(yz)))],[0])
        panel('B upright wall',[(left,48.14),(span,48.14),(span,knee-.17),(left,knee-.17)])
        panel('B wall above break',[(left,knee+.17),(span,knee+.17),(span,280),(brow,280),(brow,head)])
    skin('B continuous head','cargo',[(-brow,head,0),(brow,head,0),(brow,280,0),(-brow,280,0)],
         [(0,1,2,3)],[0])
    design['shoulder']={'profilesCm':profiles,'originalClearOpeningCm':[178,250],
                        'faceCm':-717.15,'returnAtCm':-727.95,'topOfWallCm':280}


def witnesses(design):
    points=[]
    for p in design['shoulder']['profilesCm']:
        for y,z,d in contour(*p):
            assert z>=250 or abs(y)>=89
            assert d<=0
            points.append([-717.15+d,y,z])
    for y in (-349.75,349.75):
        points.append([-717.15,y,280])
    return points


def export_backings(out,main_name,design):
    from ship_frames import original,parts
    profiles=[dict(name=main_name,slots=design['slots'],triangles=design['triangles'])]
    for id_ in ('part_01059','part_01062','part_01064','part_01069'):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        part=parts[id_]
        obj=original(part)
        seat_backing(obj,part['origin'][1])
        obj.name='batch_005_'+id_
        bpy.context.view_layer.objects.active=obj
        obj.select_set(True)
        bpy.ops.export_scene.fbx(filepath=str(out/(obj.name+'.fbx')),use_selection=True,
            object_types={'MESH'},axis_forward='-Y',axis_up='Z',apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',mesh_smooth_type='OFF',bake_anim=False)
        profiles.append(dict(name=obj.name,slots=part['slots'],triangles=part['triangles']))
    (out/'profiles.json').write_text(json.dumps(profiles,indent=2),encoding='utf8')
