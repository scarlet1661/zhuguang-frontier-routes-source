"""R24 pilot seat, boarding tread and pedal box. Build in the open R23, in hull cm.

The R23 entrance view reads as one dark chair stamping above a bare deck. At the
pilot eye the broad rubber pedals read like uninterrupted bars. Use the existing
upper/lower pedal pivots, rail gauge, cushion tailoring and floor plate joints.
"""
from math import cos, exp, hypot, pi, radians, sin

import bmesh
import bpy
from mathutils import Vector


# Blender +X forward, horizontal FOV in degrees.
VIEWS = {
    "boarding": ((471, 62, 156), (661, 2, 55), 85),
    "boots": ((725, 0, 187), (805, 0, 43), 75),
}

PAN = "Back | pressed access pan between hinge rails"
SEAT = "Upholstery | waterfall seat and formed thigh rolls"
ARM = "Seat works | moulded forearm pad"
RAIL = "Seat rail | extruded floor track"
TREAD = "K01 pedals | moulded sole tread with water channels"
HEEL = "K01 pedals | longitudinal pressed heel slide "
FLOOR_MODULE = "Cabin | lining, side services and window header"
RUBBER = "K01 pedals | oil resistant tread compound"
GRIT = "Pedal well | bonded charcoal phenolic grit"
METAL = "Retainer | hard satin edge"
RAIL_COAT = "Frame | anthracite anodised aluminium"
OXIDE = "Cabin | charcoal anodised rail"
VERT = Vector((.44520, 0, .89543))
FACE = Vector((-.89543, 0, .44520))


def ease(t):
    t = min(1., max(0., t))
    return t*t*(3-2*t)


def _mesh(name, vertices, faces, materials, slots):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for material in materials:
        mesh.materials.append(bpy.data.materials[material])
    mesh.polygons.foreach_set("material_index", slots)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    uv = mesh.uv_layers.new(name="Formed surface cm")
    for f in mesh.polygons:
        f.use_smooth = len(f.vertices) == 4
        axis = max(range(3), key=lambda i: abs(f.normal[i]))
        a, b = ((1, 2), (0, 2), (0, 1))[axis]
        for loop in f.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.data[loop].uv = (p[a]/16, p[b]/16)
    mesh.set_sharp_from_angle(angle=radians(43))
    return mesh


def _loft(name, rings, mats, bands):
    """A closed pressing, with a material per band or a section-specific band list."""
    n = len(rings[0])
    vertices = [v for row in rings for v in row]
    faces, slots = [], []
    for i, band in enumerate(bands):
        for j in range(n):
            a, b = i*n+j, i*n+(j+1) % n
            faces.append((a, b, b+n, a+n))
            slots.append(band[j] if isinstance(band, list) else band)
    faces.extend([tuple(reversed(range(n))), tuple(range(len(vertices)-n, len(vertices)))])
    slots.extend([0, 0])
    return _mesh(name, vertices, faces, mats, slots)


def _skin(name, nu, nv, point, material, flat_bed=False):
    """Thin, closed removable insert. Its underside follows the actual supporting part."""
    vertices, faces = [], []
    stride = nu+1
    layer = stride*(nv+1)
    rim = (list(range(stride)) + [j*stride+nu for j in range(1, nv+1)]
           + [nv*stride+i for i in reversed(range(nu))]
           + [j*stride for j in reversed(range(1, nv))])
    for top in ((True,) if flat_bed else (True, False)):
        k = len(vertices)
        for j in range(nv+1):
            for i in range(nu+1):
                vertices.append(point(2*i/nu-1, 2*j/nv-1, top))
        for j in range(nv):
            for i in range(nu):
                a = k+j*stride+i
                faces.append((a, a+1, a+stride+1, a+stride))
    if flat_bed:
        for a in rim:
            j, i = divmod(a, stride)
            vertices.append(point(2*i/nu-1, 2*j/nv-1, False))
        centre = len(vertices)
        vertices.append(point(0., 0., False))
    for i, a in enumerate(rim):
        j = (i+1) % len(rim)
        b = rim[j]
        under_a, under_b = (layer+i, layer+j) if flat_bed else (layer+a, layer+b)
        faces.append((a, b, under_b, under_a))
        if flat_bed:
            faces.append((under_a, under_b, centre))
    return _mesh(name, vertices, faces, [material], [0]*len(faces))


def _add(changes, mesh, module, like=None):
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.data.collections[module].objects.link(obj)
    if like is not None and like.parent:
        obj.parent = like.parent
        obj.matrix_parent_inverse = like.matrix_parent_inverse.copy()
        obj.matrix_basis = like.matrix_basis.copy()
    changes.append(dict(object=obj.name, module=module, action="add"))
    return obj


def _edit(changes, obj, module):
    if module not in {c.name for c in obj.users_collection}:
        raise ValueError(("Unexpected R23 collection", obj.name, module))
    changes.append(dict(object=obj.name, module=module, action="edit"))


def _surface(obj, axis, start, direction):
    """Return the hit on this evaluated substrate, in hull coordinates."""
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    inv = evaluated.matrix_world.inverted()
    ray = inv.to_3x3() @ Vector(direction)

    def cast(a, b):
        p = (start, a, b) if axis == 0 else (a, b, start)
        hit, q, _, _ = evaluated.ray_cast(inv @ Vector(p), ray)
        if not hit:
            raise ValueError(("Missing supporting surface", obj.name, a, b))
        return (evaluated.matrix_world @ q)[axis]
    return cast


def _seat(changes):
    objects = bpy.context.scene.objects
    pan = objects[PAN]
    backing = _surface(objects["part_00064"], 0, 648., (1, 0, 0))
    # Draw the lower stamping away from approaching boots, leaving the four
    # captive screws, edge hem and both shoulder embosses in their R23 positions.
    for v in pan.data.vertices:
        x, y, z = v.co
        contour = ((y/16.9)**6+((z-98.1)/11.2)**6)**(1/6)
        if contour < 1:
            # The underlying R22 chair shell narrows behind the two flanks.
            # v.co is the forward side of the solidified pressing.
            depth = min(1.67, backing(y, z)-x-.23)
            v.co.x += max(0., depth)*ease((1-contour)/.17)
    pan.data.update()
    _edit(changes, pan, "K01 | removable headrest and load shell")
    bpy.context.view_layer.update()
    rear = _surface(pan, 0, 648., (1, 0, 0))

    def scuff(u, v, top):
        # Boot toes hit the three wide sacrificial lands; their ends taper into
        # the moulding. The upper and lower lips stay behind the original face.
        z = 98.1+8.2*v
        y = u*(14.05-1.7*ease((abs(v)-.73)/.27))
        edge = ease((1-abs(u))/.095)*ease((1-abs(v))/.12)
        lane = (z-96.0-.018*y*y) / 4.65
        crest = ease((cos(2*pi*lane)+.15)/.95)
        wear = .30*exp(-((y-2)/6.3)**2)
        height = .10+edge*(.44+(.53-wear)*crest) if top else -.035
        return rear(y, z)-height, y, z

    _add(changes, _skin("R24 Seat | recessed lower kick rubber", 40, 48, scuff, RUBBER),
         "K01 | removable headrest and load shell")

    cushion = objects[SEAT]
    for v in cushion.data.vertices:
        x, y, z = v.co
        # Tailored pressure darts near the front waterfall, away from the lap
        # harness bedding, original piping and returned foam perimeter.
        mask = ease((z-65)/2)*ease((17-abs(y))/3)*ease((x-739)/3)*ease((750-x)/2)
        line = 745.9-.020*y*y+.065*y
        v.co.z -= mask*(.72*exp(-((x-line)/1.15)**2)+.27*exp(-((x-line-2.75)/1.3)**2))
    cushion.data.update()
    _edit(changes, cushion, "K01 | seat cover and foam set")

    for side, suffix in ((-1, ""), (1, ".001")):
        pad = objects[ARM+suffix]
        for v in pad.data.vertices:
            x, y, z = v.co
            dy = side*y-45.45
            shape = (((x-712)/17.8)**6+(dy/6.25)**6)**(1/6)
            v.co.z -= 1.22*ease((1-shape)/.18)*ease((z-87.1)/1.8)
        pad.data.update()
        module = "K01 | pilot seat carriage and arm pads"
        _edit(changes, pad, module)
        bpy.context.view_layer.update()
        foundation = _surface(pad, 2, 102., (0, 0, -1))

        def contact(u, v, top):
            x = 712+14.4*u
            y = side*(45.45+v*(4.50-1.1*ease((abs(u)-.75)/.25)))
            fade = ease((1-abs(u))/.10)*ease((1-abs(v))/.16)
            elbow = .46*exp(-((x-705.8)/6.4)**2-(v/.69)**2)
            height = .07+fade*(.86-elbow) if top else -.035
            return x, y, foundation(x, y)+height

        _add(changes, _skin(f"R24 Seat | captured elbow insert {side}", 48, 18, contact,
                            f"Field | woven graphite palm bolster {side}"), module)


def _rails(changes):
    for suffix in ("", ".001"):
        rail = bpy.context.scene.objects[RAIL+suffix]
        profile = [p.co.copy() for p in rail.data.vertices[:12]]
        if len(rail.data.vertices) != 24 or abs(profile[5].z-41.5) > .001:
            raise ValueError("Expected original two-ended I section on "+rail.name)
        # Keep both end faces, the running plane and the under-flange hooks.
        # Relieve the shoulders beside the bright central wheel contact lane;
        # both grease run-outs stop short of the end stops.
        rings, bands = [], []
        fractions = (.065, .11, .155, .19, .81, .845, .89, .935)
        for x, load in ((670, 0), (679, 0), (682, .46), (688, 1), (748, 1),
                        (754, .5), (758, 0), (766, 0)):
            insert = []
            for f, h in zip(fractions, (0, .12, .18, 0, 0, .18, .12, 0)):
                p = profile[5].lerp(profile[6], f)
                p.z -= h*load
                insert.append(p)
            row = [*profile[:6], *insert, *profile[6:]]
            rings.append([(x, p.y, p.z) for p in row])
            if len(rings) > 1:
                slots = [0]*len(row)
                if 682 <= x <= 754:
                    slots[9] = 1
                bands.append(slots)
        rail.data = _loft("R24 Seat | running crown "+str(round(profile[0].y)), rings,
                          [RAIL_COAT, METAL], bands)
        _edit(changes, rail, "Pilot station | seat fittings and footwell")


def _outline(l, w, cut):
    return [(-l+cut, -w), (l-cut, -w), (l, -w+cut), (l, w-cut),
            (l-cut, w), (-l+cut, w), (-l, w-cut), (-l, -w+cut)]


def _boarding(changes):
    # The threshold rail ends at X453. No pan bridges a structural plate
    # joint. The side treads are outside the carriage and its index rack.
    for tag, x, y, l, w, host in (
        ("entry", 565, 0, 49, 45, "Entry frame and tread | batch_003_part_00739"),
        ("port step", 681, 68, 40, 15, "Hull lining | CockpitMesh_0756"),
        ("starboard step", 681, -68, 40, 15, "Hull lining | CockpitMesh_0757"),
    ):
        top = _surface(bpy.context.scene.objects[host], 2, 10., (0, 0, -1))
        z = top(x, y)
        rings = []
        for inset, h in ((.32, -.035), (0, .015), (.26, .19), (1.02, .37),
                         (1.37, .37), (1.64, .19), (1.73, .135)):
            ring = []
            for dx, dy in _outline(l-inset, w-inset, 3.8):
                if abs(top(x+dx, y+dy)-z) > .015:
                    raise ValueError(("Floor joint under tread", tag, dx, dy))
                ring.append((x+dx, y+dy, z+h))
            rings.append(ring)
        _add(changes, _loft("R24 Deck | "+tag+" rolled tray", rings, [OXIDE, METAL],
                            [0, 0, 0, 1, 0, 0]), FLOOR_MODULE)
        for lane in ((-1, 1) if tag == "entry" else (0,)):
            half = w/2-1.55 if lane else w-2.18
            cy = y+lane*(half+.59)
            run = l-2.17

            def grip(u, v, upper):
                dx = run*u
                dy = v*(half-3.5*ease((abs(dx)-run+3.5)/3.5))
                edge = ease((1-abs(u))*run/1.25)*ease((1-abs(v))*half/1.1)
                # Interleaved drainage flutes are open at their ends. The high
                # points are worn down on the inboard foot-turning line.
                phase = (dx+.31*abs(dy)+.11*dy)/6.7
                tooth = ease((cos(2*pi*phase)+.22)/.88)
                worn = .17*exp(-((dx-4)/20)**2-((dy+lane*3)/7)**2)
                h = .17+edge*(.105+(.31-worn)*tooth) if upper else .118
                return x+dx, cy+dy, z+h

            _add(changes, _skin(f"R24 Deck | {tag} lift-out non-slip {lane}", 146,
                                24, grip, GRIT, flat_bed=True), FLOOR_MODULE)


def _fastener(label, side, along):
    # Captive six-lobe drive, socket floor below the surrounding burnished rim.
    # The shank seats in the casting, within the plate's original thickness.
    rings = []
    for radius, w, lobes in ((.49, -.19, 0), (.56, .06, 0), (.79, .22, 0),
                             (.79, .28, 0), (.68, .37, 0), (.32, .37, .12),
                             (.28, .31, .12), (.25, .14, .10)):
        ring = []
        for i in range(48):
            a = 2*pi*i/48
            r = radius*(1+lobes*cos(6*a))
            ring.append(Vector((819, 25*side+r*cos(a), 53.2))
                        +VERT*(along+r*sin(a))+FACE*w)
        rings.append(ring)
    return _loft(label, rings, [OXIDE, METAL], [0, 0, 0, 1, 1, 1, 0])


def _pedals(changes):
    module = "K01 line | foot controls"
    for side, suffix in ((-1, ""), (1, ".001")):
        tread = bpy.context.scene.objects[TREAD+suffix]
        if not tread.parent or tread.parent.name != f"K01 pedals | toe lever {side}":
            raise ValueError(("Unexpected tread linkage", tread.name))
        centre = Vector((819, 25*side, 53.2))
        for vertex in tread.data.vertices:
            delta = vertex.co-centre
            u, v, w = delta.y, delta.dot(VERT), delta.dot(FACE)
            # Open a slanted longitudinal escape channel through the existing
            # transverse lugs. Cuts never move the outer edge towards a boot.
            escape = abs(abs(u)-4.60-.12*side*v)
            cut = .37*ease((1.18-escape)/.75)*ease((10.6-abs(v))/1.40)
            wear = .16*exp(-((u-.8*side)/4.1)**2-((v-2.3)/6.4)**2)
            target = w-min(max(w-.38, 0.), cut+wear)
            for station in (-8.35, 8.85):
                r = hypot(u, v-station)
                target -= max(target-.185, 0.)*ease((1.35-r)/.46)
            vertex.co -= FACE*(w-target)
        tread.data.update()
        _edit(changes, tread, module)
        for station in (-8.35, 8.85):
            label = f"R24 Pedal | bed retainer {side} {station}"
            _add(changes, _fastener(label, side, station), module, tread)
        heel = bpy.context.scene.objects[HEEL+str(side)]
        for vertex in heel.data.vertices:
            x, y, _ = vertex.co
            dy = (y-25*side)*side
            # Keep the narrow steel slide smooth at heel centre. Two drawn
            # guide walls develop towards the outboard side, then die into the
            # original corrugations well before the toe mechanism.
            mask = ease((x-784)/4)*ease((810-x)/4)
            shift = .044*(x-796)
            high = .49*exp(-((dy-8.0-shift)/1.30)**2)
            low = .11*exp(-((dy-5.5-shift)/2.5)**2)
            vertex.co.z += mask*(high-low)
        heel.data.update()
        _edit(changes, heel, module)


def build():
    """Build this fitting in memory and return native source-map change records."""
    if bpy.data.objects.get("R24 Seat | recessed lower kick rubber"):
        raise ValueError("R24 pilot seat and footwell already fitted")
    changes = []
    _seat(changes)
    _rails(changes)
    _boarding(changes)
    _pedals(changes)
    bpy.context.view_layer.update()
    return changes
