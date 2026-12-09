"""R23 detachable wing instruments. Run build() in the open R22 ship (Blender cm)."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "K01HelmClayOptions"))
from detail_measure import deck


GROUP = "R23 | Wing service stations"
PORT_WELL = "Power bay | rolled shoulder and inset dark well"
NAV_WELL = "Navigation well | flared die-cast throat"
OLD_GRIP = "Throttle | thumb shoulder and scalloped elastomer"
CAST = "K01 quadrant | graphite blue cast enamel"
SAGE = "Binnacle | field-grey stoved enamel"
OXIDE = "K01 quadrant | black oxide sleeve"
METAL = "K01 quadrant | honed nickel guide bevel"
RUBBER = "K01 quadrant | replaceable charcoal rubber"


def deck_matrix(side):
    origin, axes = deck(side)
    matrix = Matrix(axes).transposed().to_4x4()
    matrix.translation = Vector(origin)
    return matrix


def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2*t)


def section_mesh(group, label, matrix, rings, materials, bands):
    """Closed ring section. Each band is an actual surface, including its return."""
    name = "R23 | " + label
    n = len(rings[0])
    faces = []
    slots = []
    for j, slot in enumerate(bands):
        k = (j + 1) % len(rings)
        for i in range(n):
            end = (i + 1) % n
            faces.append((j*n+i, j*n+end, k*n+end, k*n+i))
            slots.append(slot)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for ring in rings for v in ring], [], faces)
    for mat in materials:
        mesh.materials.append(bpy.data.materials[mat])
    mesh.polygons.foreach_set("material_index", slots)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.set_sharp_from_angle(angle=math.radians(36))
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    obj.matrix_world = matrix
    return obj


def opening(name, matrix, contour_size):
    """Corresponding upper cut and lower bearing of the actual R22 throat."""
    old = bpy.data.objects[name]
    transform = matrix.inverted() @ old.matrix_world
    points = [transform @ v.co for v in old.data.vertices]
    if len(points) != 6 * contour_size:
        raise ValueError("Unrecognised R22 throat: " + name)
    top = points[:contour_size]
    bottom = points[-contour_size:]
    if any(abs(p.z - 119.30) > .002 for p in top):
        raise ValueError("Wing deck registration changed: " + name)
    # Long straight runs in R22 consist of a single edge. Add samples there
    # so the raised shoulder can run out into the thumb/tool access on the flat.
    bottom_samples, top_samples = [], []
    for i in range(contour_size):
        k = (i+1) % contour_size
        steps = max(1, math.ceil((top[k]-top[i]).length / .70))
        for j in range(steps):
            top_samples.append(top[i].lerp(top[k], j/steps))
            bottom_samples.append(bottom[i].lerp(bottom[k], j/steps))
    return top_samples, bottom_samples


def port_coaming(group, frame, top, seat):
    # The aft/inboard sides remain low for switching and probing. The outboard
    # cheek rises behind the power switches. The fold is let down between the
    # two switch stations, giving access to the removable panel's outer edge.
    rings = [[] for _ in range(12)]
    for p, q in zip(top, seat):
        u, v = p.x, p.y
        outward = Vector((u+9.95, v-16.575, 0)).normalized()
        shoulder = ease((-u-6)/12) * ease((v+.3)/7)
        thumb = math.exp(-((v-14.4)/3.35)**4)
        h = .45 + shoulder*(4.75-2.10*thumb)
        foot = .42 + 2.75*shoulder
        flange = (
            p+outward*foot+Vector((0,0,-.065)),
            p+outward*foot+Vector((0,0,.10)),
            p+outward*(foot-.12)+Vector((0,0,.22)),
            p+outward*(foot*.72)+Vector((0,0,.24)),
            p+outward*(foot*.61)+Vector((0,0,.42*h)),
            p+outward*(foot*.32)+Vector((0,0,h-.13)),
            p+outward*(foot*.26)+Vector((0,0,h)),
            p.lerp(q,.17)+Vector((0,0,h+.12)),
            p.lerp(q,.31)+Vector((0,0,h-.11)),
            q.lerp(p,.23)+Vector((0,0,.08)),
            q,
            q+Vector((0,0,-.22)),
        )
        for ring, pt in zip(rings, flange):
            ring.append(pt)
    return section_mesh(group, "Port power drawer drawn shoulder", frame, rings,
                        [CAST, OXIDE], [1,0,0,0,0,0,0,0,0,1,1,1])


def nav_components():
    names = [
        "Survey jog wheel | bearing and seal", "Navigation well | cassette perimeter and gasket",
        "Navigation well | machined wheel deck", "Navigation keys | sloped front and return flanges",
        "Navigation keys | punched keyboard carrier", "Navigation | thumb-cupped wheel and fluted driving rim",
        "Navigation | indexed ivory wheel inlay", "R9 | range encoder cast thumb fence",
        "Plate legend | SURVEY RANGE", "Plate legend | MIN", "Plate legend | MAX.001",
    ]
    names.extend(f"Inlaid scale division.{i:03}" for i in range(37,64))
    names.extend(f"Service captive | counterbore, shoulder and broached drive.{i:03}" for i in range(6,11))
    # These twelve keycaps and their inlays belong only to this keyboard.
    for prefix, count in (("Survey | sculptured navigation key",12),
                          ("Survey | key ",12), ("Survey | moulded home mark",3)):
        keys = [ob.name for ob in bpy.context.scene.objects if ob.name.startswith(prefix)]
        if len(keys) != count:
            raise ValueError("Unexpected R22 keyboard: " + prefix)
        names.extend(keys)
    objects = [bpy.data.objects[n] for n in names]
    if any(o.parent or o.hide_render for o in objects):
        raise ValueError("Unexpected R22 navigation cassette assembly")
    return objects


def nav_cradle(group, frame, top, seat, pitch):
    # Fixed to the original horizontal aperture. A socket higher at the back
    # carries the *whole* raked cassette. The dark inner fold ends under the
    # existing rubber gasket. The circumferential relief is an extraction joint.
    rings = [[] for _ in range(13)]
    for p, q in zip(top, seat):
        outward = Vector((p.x-5.9, p.y-16., 0)).normalized()
        # Leave the paper-strip mouth open at the near end.
        width = .37 + .79*ease((p.y+4)/8)
        foot = p + outward*width
        crown = pitch @ p
        land = pitch @ q
        knee = foot.lerp(crown, .46) + outward*.22
        shoulder = crown + outward*.28
        ring_points = (
            foot+Vector((0,0,-.07)), foot+Vector((0,0,.11)),
            foot-outward*.10+Vector((0,0,.23)),
            p+outward*(width*.65)+Vector((0,0,.25)),
            knee, shoulder+Vector((0,0,.13)),
            crown+outward*.16+Vector((0,0,.28)), crown+Vector((0,0,.32)),
            crown.lerp(land,.28)+Vector((0,0,.20)),
            crown.lerp(land,.58), land, land+Vector((0,0,-.21)),
            p.lerp(q,.28)+Vector((0,0,-.40)),
        )
        for ring, pt in zip(rings, ring_points):
            ring.append(pt)
    return section_mesh(group, "Starboard chart keyboard raked socket", frame, rings,
                        [SAGE, CAST, OXIDE], [2,1,1,0,0,0,0,1,1,1,2,2,2])


def grip(group, frame):
    # Through-spindle and two docking ferrules share the original grip axis.
    # The underside at the two stock clamp saddles remains round. The thumb
    # plunger at the inboard end remains an independent original control.
    def clear_clamp_drive(u, z):
        # Both original six-lobe drives top out at z=132.28. Relieve the
        # underside at the ferrules, fading back to round at the saddle lands.
        end = ease((abs(u-20)-5.26)/.77)
        return z - .54*end*min(z-133.4,0)

    core = []
    for u, f, bore in ((12.98,1,False),(13.15,1,False),(13.27,.95,False),
                       (13.50,.96,False),(13.66,.87,False),(14.0,.87,False),
                       (14.36,.87,False),(14.78,.87,False),(25.22,.87,False),
                       (25.64,.87,False),(26.0,.87,False),(26.34,.87,False),
                       (26.50,.96,False),(26.73,.95,False),(26.85,1,False),
                       (27.02,1,False),(27.02,1,True),(12.98,1,True)):
        ring = []
        for j in range(64):
            a = math.tau*j/64
            ry, rz = (.66,.66) if bore else (2.37*f,1.79*f)
            z = 133.4+rz*math.sin(a)
            ring.append((u,14.5+ry*math.cos(a),z if bore else clear_clamp_drive(u,z)))
        core.append(ring)
    spindle = section_mesh(group, "Port throttle through sleeve and ferrules", frame, core,
                           [OXIDE, METAL], [1,1,0,0,0,0,0,0,0,0,0,0,0,1,1,0,0,0])

    # Palm side flares towards the heel of the hand; four wide finger lands on
    # the return replace the closely spaced ribs. End rings wrap back onto the
    # removable sleeve, so its junction reads in profile as well as from above.
    shell = []
    for i in range(81):
        t = i/80
        u = 13.45 + 13.10*t
        swell = ease(min(t,1-t)*7)
        scallop = sum(math.exp(-((u-c)/.88)**2) for c in (15.6,18.45,21.35,24.25))
        ring = []
        for j in range(64):
            a = math.tau*j/64
            y, z = math.cos(a), math.sin(a)
            crown = ease((z+.1)/.86)
            v = math.copysign(abs(y)**(.94-.24*swell),y)
            h = math.copysign(abs(z)**(.92-.23*swell),z)
            heel = max(0.,-y)
            radius = 2.32 + swell*(.50 + 1.32*heel*crown - .52*scallop*heel*(1-crown))
            z = 133.4+h*(1.75+swell*(.20+1.00*crown))
            ring.append((u,14.5+radius*v-.52*crown*swell,clear_clamp_drive(u,z)))
        shell.append(ring)
    for u in (26.55,26.0,25.64,25.22,14.78,14.36,14.0,13.45):
        shell.append([(u,14.5+2.11*math.cos(math.tau*j/64),
                       clear_clamp_drive(u,133.4+1.59*math.sin(math.tau*j/64)))
                      for j in range(64)])
    sleeve = section_mesh(group, "Port throttle broad palm and finger return", frame, shell,
                          [RUBBER], [0]*len(shell))
    old = bpy.data.objects[OLD_GRIP]
    for ob in (spindle,sleeve):
        ob.parent = old.parent
        ob.matrix_parent_inverse = old.parent.matrix_world.inverted()
    return sleeve


def build():
    """Return the R23 collection. Changes are in memory; the caller owns saving."""
    if bpy.data.collections.get(GROUP):
        raise ValueError("R23 wing stations already installed")
    port, starboard = deck_matrix(-1), deck_matrix(1)
    left = opening(PORT_WELL,port,56)
    right = opening(NAV_WELL,starboard,70)
    instruments = nav_components()
    old_grip = bpy.data.objects[OLD_GRIP]
    if not old_grip.parent or old_grip.parent.name != "throttle":
        raise ValueError("Missing moving R22 throttle")
    for name in (SAGE,CAST,OXIDE,METAL,RUBBER):
        if name not in bpy.data.materials:
            raise ValueError("Missing wing finish: " + name)
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    # Pivot below the front edge so the lower leg remains seated over the full
    # aperture, even at the low end. The paper and gear selectors stay level.
    axis = Vector((0,-5.8,118.45))
    pitch = Matrix.Translation(axis+Vector((0,0,.95))) @ Matrix.Rotation(
        math.radians(11),4,'X') @ Matrix.Translation(-axis)
    shoulder = port_coaming(group,port,*left)
    cradle = nav_cradle(group,starboard,*right,pitch)
    sleeve = grip(group,port)
    # Empty at the physical keyboard pivot. Unparented R22 part matrices and
    # text geometry are retained; setting this one parent transform tilts them.
    carrier = bpy.data.objects.new("R23 | Starboard removable navigation cassette", None)
    group.objects.link(carrier)
    carrier.empty_display_size = 2
    mount = starboard @ Matrix.Translation(axis)
    carrier.matrix_world = mount
    for ob in instruments:
        ob.parent = carrier
        ob.matrix_parent_inverse = mount.inverted()
    carrier.matrix_world = starboard @ pitch @ Matrix.Translation(axis)
    for name, replacement in ((PORT_WELL,shoulder),(NAV_WELL,cradle),(OLD_GRIP,sleeve)):
        old = bpy.data.objects[name]
        old.hide_render = True
        old.hide_viewport = True
        replacement["replaces"] = name
    group["reused_navigation_parts"] = len(instruments)
    bpy.context.view_layer.update()
    return group
