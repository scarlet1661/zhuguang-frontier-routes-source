"""Four retained K-01 reading lamps and their removable, sidewall-fed trim.

All coordinates are author-space centimetres. build() adds one private collection.
The original lenses, drivers, decklights and pressure-shell geometry stay live.
"""
import math

import bmesh
import bpy
from mathutils import Vector


GROUP = "R11 | Overhead lamp troughs and cabinet returns"
LAMP_CENTRES = (621., 701.)
LAMP_Y = 134.
BRACKET_STATIONS = (600., 661., 719.)


def build():
    if GROUP in bpy.data.collections:
        raise ValueError(f"{GROUP} is already in the scene")
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    mats = bpy.data.materials
    finish = (mats["Cabin | warm grey glass-reinforced trim"],
              mats["Cabin | charcoal anodised rail"],
              mats["Cabin | compressed shadow seal"],
              mats["Cabin | dark olive service panel"],
              mats["Cabin | champagne anodised retainer"])

    def sweep(name, rings, ids, cyclic=False):
        count, n = len(rings), len(rings[0])
        faces, slots = [], []
        for i in range(count if cyclic else count - 1):
            ii = (i + 1) % count
            for j in range(n):
                jj = (j + 1) % n
                faces.append((i*n+j, i*n+jj, ii*n+jj, ii*n+j))
                slots.append(ids[j])
        if not cyclic:
            faces.extend((tuple(reversed(range(n))), tuple(range((count-1)*n, count*n))))
            slots.extend((ids[0], ids[0]))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([p for loop in rings for p in loop], [], faces)
        for mat in finish:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", slots)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            poly.use_smooth = len(poly.vertices) == 4
            axis = max(range(3), key=lambda k: abs(poly.normal[k]))
            a, b = ((1, 2), (0, 2), (0, 1))[axis]
            for li in poly.loop_indices:
                p = mesh.vertices[mesh.loops[li].vertex_index].co
                uv.data[li].uv = (p[a]/16, p[b]/16)
        mesh.set_sharp_from_angle(angle=math.radians(42))
        obj = bpy.data.objects.new(name, mesh)
        group.objects.link(obj)
        return obj

    def rounded(w, h, r):
        outline = []
        for sx, sy, quadrant in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
            for i in range(9):
                a = (quadrant + i/8)*math.pi/2
                outline.append((sx*(w*.5-r) + r*math.cos(a),
                                sy*(h*.5-r) + r*math.sin(a)))
        return outline

    # Follow the actual underlying roof; the forward bay enters a crown loft.
    # Source surfaces are static world-space in the editable flight deck.
    names = ("Hull lining | Cockpit_n0014", "Hull lining | CockpitWallReturn",
             "Canopy return | continuous crown", "Quarter light return | formed inner cheek")
    support = [(o, o.matrix_world.inverted()) for o in bpy.context.scene.objects
               if o.type == "MESH" and o.name.startswith(names)]
    if not support:
        raise ValueError("Cabinet sides and the retained pressure roof are required")
    cached = {}

    def substrate(x, y):
        key = (x, y)
        if key in cached:
            return cached[key]
        p = Vector((x, y, 225))
        d = Vector((0, 0, 1))
        hits = []
        for o, inv in support:
            hit, pos, _, _ = o.ray_cast(inv @ p, inv.to_3x3() @ d)
            if hit:
                hits.append((o.matrix_world @ pos).z)
        if not hits or not 231 < min(hits) < 247:
            raise ValueError(f"No trim mounting surface at {x:.2f},{y:.2f}: {hits}")
        cached[key] = min(hits)
        return cached[key]

    for side, name in ((-1, "Starboard"), (1, "Port")):
        def seat(x, abs_y, depth):
            y = side * abs_y
            return (x, y, substrate(x, y) - depth)

        for centre in LAMP_CENTRES:
            # Open ring with a rolled lower edge; the original 37.5 x 3.11 lens
            # and its two end fasteners lift out through the unobstructed mouth.
            cross = ((.00,-.09),(.00,.16),(.13,.34),(.35,.40),(.67,.52),
                     (1.05,.94),(1.26,1.20),(1.43,1.27),(1.61,1.22),
                     (1.77,1.09),(1.85,.86),(1.85,.73),(1.73,.67),
                     (1.65,.76),(1.42,.81),(1.29,.60),(.81,.01),(.73,-.09))
            contours = [rounded(49.3-2*k, 10.1-2*k, 3.02-k) for k, _ in cross]
            rings = [[seat(centre+loop[i][0], LAMP_Y+loop[i][1], d)
                      for loop, (_, d) in zip(contours, cross)] for i in range(len(contours[0]))]
            sweep(f"{name} lamp {int(centre)} | pressed retaining trough", rings,
                  (2,2,0,0,0,0,0,0,0,1,1,1,1,1,1,0,0,0), True)

        # The conduit cover sits outboard of both luminous slots. At its ends
        # the section draws in toward its folded rail instead of ending square.
        cover = ((138.62,-.08),(138.62,.11),(138.71,.26),(138.87,.40),
                 (139.18,.51),(139.67,.55),(139.94,.66),(140.25,.87),
                 (140.57,.96),(141.11,.96),(141.57,.83),(142.12,.77),
                 (147.13,.77),(148.04,.82),(148.54,.99),(149.0,1.31),
                 (149.47,1.46),(149.94,1.45),(150.20,1.34),(150.35,1.14),
                 (150.40,.65),(150.64,.47),(150.78,.27),(150.78,-.08))
        stations = ((594.,.25),(594.30,.38),(595.10,.57),(596.70,.79),(599.,.95),
                    (604.,1.),(621.,1.),(641.,1.),(661.,1.),(681.,1.),(701.,1.),
                    (716.,1.),(720.,.94),(723.,.83),(725.,.62),(726.1,.38),(726.4,.25))
        rings = []
        for x, scale in stations:
            end = max(.07, min(1., (x-594.)/1.6,(726.4-x)/1.6))
            rings.append([seat(x,138.6+(y-138.6)*scale,d*end) for y,d in cover])
        sweep(name+" | pressed cable-access cover with captive lip", rings,
              (2,2,0,0,0,0,0,0,0,0,3,3,3,0,0,0,0,1,1,1,1,2,2,2))

        # Continuous developed corner molding beds into both the cove and the
        # flat headliner. Each transverse end shoe bears on its square shoulder.
        cove = ((160.4,-.09),(160.4,.14),(160.60,.32),(161.12,.43),
                (161.69,.48),(162.36,.63),(163.07,.97),(163.72,1.33),
                (164.37,1.49),(164.94,1.48),(165.51,1.34),(166.15,.92),
                (166.86,.64),(168.0,.65),(168.67,.83),(169.19,.95),
                (169.72,.83),(170.10,.60),(170.25,.40),(170.25,-.09))
        # Tracking the transition in one-centimetre stations also preserves its
        # convex silhouette where the wing-to-windscreen scarf begins.
        sections = [582.45,583.1,584.3,586.0] + list(range(588,703,2)) + list(range(703,726)) + [725.6,726.2]
        rings = []
        for x in sections:
            taper = max(.35,min(1,(728-x)/4.4))
            turn = max(0.,min(1,(x-582.45)/4.8,(726.2-x)/3.4))
            turn = turn*turn*(3-2*turn)
            rings.append([seat(x,164+(y-164)*taper,d*taper*turn-.045*(1-turn))
                          # Keep finite sheet thickness when its exposed lip is sunk.
                          if d>=0 else seat(x,164+(y-164)*taper,d-.03)
                          for y,d in cove])
        sweep(name+" | returned ceiling-to-cabinet molding", rings,
              (2,2,0,0,0,0,0,0,0,0,0,0,1,1,1,0,0,2,2,2))

        for x in BRACKET_STATIONS:
            # Both folded feet land on real structure. The shallow pressed rib
            # between them bridges the service edge to the outer cove molding.
            cross = ((-1,-.08),(-1,.15),(-.97,.29),(-.78,.38),(-.64,.45),
                     (-.49,.70),(-.40,.80),(-.23,.84),(.30,.84),(.45,.76),
                     (.63,.48),(.76,.38),(.95,.30),(1,.17),(1,-.08))
            rings=[]
            for y,w,depth in ((149.26,2.86,.72),(149.50,2.88,1.29),(149.98,2.92,1.48),
                               (150.60,2.73,1.44),(151.62,2.29,1.16),(153.1,1.88,.94),
                               (155.5,1.60,.93),(158.5,1.69,.94),(160.1,1.92,1.05),
                               (161.4,2.29,1.20),(162.52,2.68,1.33),(163.6,2.65,1.32),
                               (164.35,2.42,1.41)):
                section=[]
                for u, d in cross:
                    h=d*(1.2 if 150.4<y<160.4 else .7)+depth
                    if d<0 and (y<=150.60 or y>=161.4):
                        # Bearing pads behind the pressed ends reach the lid and
                        # molding, even where the forward lid narrows into its tip.
                        h=.08
                    section.append(seat(x+u*w,y,h))
                rings.append(section)
            sweep(name+f" | formed cabinet take-up shoe {int(x)}", rings,
                  (1,1,0,0,0,0,0,0,0,0,0,0,0,1,1))

        for x in (603.,717.):
            # Actual indented drive across the front wall of the retainer, with
            # blued steel at the slot bottom and unpainted burnishing at its rim.
            y=144.4
            pass_rings=[]
            for u in (-.91,-.88,-.76,-.57,-.35,-.18,-.105,.105,.18,.35,.57,.76,.88,.91):
                v=math.sqrt(.94**2-u**2)
                floor=.99 if abs(u)<.15 else 1.15
                pass_rings.append([seat(x+u,y+offset,depth) for offset,depth in
                                   ((-v,.75),(-v,1.),(-v*.94,1.11),(-v*.83,floor),
                                    (v*.83,floor),(v*.94,1.11),(v,1.),(v,.75))])
            sweep(name+f" | inset cable quarter-turn {int(x)}",pass_rings,(1,1,4,1,4,1,1,1))
    return group
