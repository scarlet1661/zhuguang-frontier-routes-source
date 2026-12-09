"""R23: a recessed lifting grip in the rear shell of the adjustable headrest (hull cm)."""

from math import cos, pi, sin

import bmesh
import bpy
from mathutils import Vector


SHELL = "Head | dished moulded rear carrier and returned lip"
PAD = "Head | one sewn pad with loaded cheeks"
MESH = "R23 | headrest carrier with undercut lift well"
SHOE = "R23 | moulded finger shoe under lift lip"


def _rear_surface(obj):
    inv = obj.matrix_world.inverted()
    direction = inv.to_3x3() @ Vector((1, 0, 0))

    def sample(y, z):
        hit, p, _, _ = obj.ray_cast(inv @ Vector((650, y, z)), direction)
        if not hit:
            raise ValueError(f"Missing {obj.name} at Y={y:.2f}, Z={z:.2f}")
        return (obj.matrix_world @ p).x

    return sample


def _outline(width, bottom, top, radius):
    """Rounded, slightly drafted aperture. Keep equal vertex counts on all stations."""
    corners = ((width-radius, top-radius), (-width+radius, top-radius),
               (-width+radius, bottom+radius), (width-radius, bottom+radius))
    points = []
    for i, (cy, cz) in enumerate(corners):
        for j in range(7):
            angle = (i+j/6)*pi/2
            points.append((cy+radius*cos(angle), cz+radius*sin(angle)))
        next_y, next_z = corners[(i+1) % 4]
        end = (next_y+radius*cos((i+1)*pi/2), next_z+radius*sin((i+1)*pi/2))
        start = points[-1]
        steps = 28 if i % 2 == 0 else 6
        points.extend((start[0]+(end[0]-start[0])*j/steps,
                       start[1]+(end[1]-start[1])*j/steps) for j in range(1, steps))
    return [(y*(.91+.09*(z-bottom)/(top-bottom)), z) for y, z in points]


def _solid(name, rows):
    n = len(rows[0])
    faces = []
    for i in range(len(rows)-1):
        for j in range(n):
            k = (j+1) % n
            faces.append((i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j))
    faces.extend((tuple(reversed(range(n))), tuple(range((len(rows)-1)*n, len(rows)*n))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p for row in rows for p in row], [], faces)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    mesh.update()
    return mesh


def build():
    """Refit the existing shell in memory. Its object, welt, pad and both posts stay in place."""
    shell = bpy.context.scene.objects[SHELL]
    if shell.data.name == MESH or bpy.data.objects.get(SHOE):
        raise ValueError("R23 headrest lift well already installed")
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    rear = _rear_surface(shell.evaluated_get(graph))
    foam = _rear_surface(scene.objects[PAD].evaluated_get(graph))
    sockets = [scene.objects["Head | blind socket"+suffix] for suffix in ("", ".001")]
    centres = [sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector())/8 for o in sockets]
    middle = (centres[0]+centres[1])/2
    half = abs(centres[0].y-centres[1].y)/2 - 2.55
    home = middle.z+7.70
    if not 9.9 < half < 10.4 or not 169.5 < home < 170.3:
        raise ValueError("Headrest sockets differ from the R22 seat")

    # The die tapers inward at the bottom and doubles back OVER the fingers at the top.
    # Last station is a planar wall: no non-planar cap triangulation or cloth breakthrough.
    wall_x = rear(middle.y, home)+2.40
    stations = (
        (-1.60, half+.40, -3.32, 3.19, 1.18),
        (-.04, half+.40, -3.32, 3.19, 1.18),
        (.05, half+.22, -3.18, 3.03, 1.10),
        (.19, half+.05, -3.01, 2.89, 1.06),
        (.38, half, -2.83, 2.84, 1.03),
        (.68, half-.08, -2.54, 2.87, 1.02),
        (1.05, half-.18, -2.23, 3.16, .98),
        (1.49, half-.31, -1.91, 3.62, .95),
        (1.77, half-.46, -1.69, 3.76, .91),
        (None, half-.85, -1.35, 3.38, .83),
    )
    rows = []
    for depth, width, bottom, top, radius in stations:
        row = []
        for dy, dz in _outline(width, bottom, top, radius):
            y, z = middle.y+dy, home+dz
            # Converge on the flat pocket wall, staying below both the original rear
            # silhouette and the actual foam. The broad factory socket haunches remain.
            x = wall_x if depth is None else rear(y, z)+depth
            if depth is not None and depth > 0:
                x = min(x, wall_x-.24*(2-depth))
            if x > foam(y, z)-.18:
                raise ValueError("Finger well reaches the cushion")
            row.append((x, y, z))
        rows.append(row)
    for j in range(-9, 10):
        for k in range(-1, 5):
            if wall_x > foam(middle.y+j, home+k)-.18:
                raise ValueError("Insufficient foam clearance behind lift well")

    # Soft finger shoe tucked into the top land. The first and last 7 mm die into
    # the hard shelf; its underside carries the fingers when lifting the headrest.
    shoe_rows = []
    for i in range(41):
        dy = -8+16*i/40
        taper = min(1., (8-abs(dy))/.7)
        y = middle.y+dy
        section = ((.26, 2.93), (.24, 2.85), (.29, 2.77), (.43, 2.70),
                   (.61, 2.69), (.82, 2.77), (1.02, 2.94), (1.28, 3.19),
                   (1.37, 3.36), (1.36, 3.55), (.98, 3.24), (.65, 3.06))
        shoe_rows.append([(rear(y, home+dz)+depth, y, home+dz+.27*(1-taper))
                          for depth, dz in section])

    # All layout checks precede the cut. Only publish the evaluated mesh after the
    # blind aperture is present and the separate rubber part has been constructed.
    rubber = bpy.data.materials["K01 seat service | neck bushes and edge welt"]
    cutter_mesh = _solid("R23 | temporary headrest draw die", rows)
    cutter = bpy.data.objects.new(cutter_mesh.name, cutter_mesh)
    shell.users_collection[0].objects.link(cutter)
    modifier = shell.modifiers.new("R23 | form lift well", 'BOOLEAN')
    try:
        modifier.operation = 'DIFFERENCE'
        modifier.solver = 'EXACT'
        modifier.object = cutter
        bpy.context.view_layer.update()
        evaluated = shell.evaluated_get(graph)
        if abs(_rear_surface(evaluated)(middle.y, home)-wall_x) > .02:
            raise RuntimeError("Headrest draw die did not form the target wall")
        result = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True,
                                                 depsgraph=graph)
    finally:
        shell.modifiers.remove(modifier)
        bpy.data.objects.remove(cutter, do_unlink=True)
        bpy.data.meshes.remove(cutter_mesh)

    shoe_mesh = _solid(SHOE, shoe_rows)
    shoe_mesh.materials.append(rubber)
    shoe = bpy.data.objects.new(SHOE, shoe_mesh)
    shell.users_collection[0].objects.link(shoe)
    result.name = MESH
    shell.data = result
    bpy.context.view_layer.update()
    return (shell, shoe)
