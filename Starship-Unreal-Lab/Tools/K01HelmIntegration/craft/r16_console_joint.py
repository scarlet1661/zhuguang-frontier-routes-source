"""Fit the two short aisle returns to the as-installed formed console skin."""
import bmesh
import bpy
from mathutils import Vector

JOINTS = ((1, 'Sidewall | folded deck return.005', 'Side console | formed cabin return.001'),
          (-1, 'Sidewall | folded deck return', 'Side console | formed cabin return'))
SETBACK_CM = .11
EDGE_RADIUS_CM = .075


def tooling_mesh(obj, graph):
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph,
                                          preserve_all_data_layers=True)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def trim(side, name, shell_name):
    spring = bpy.data.objects[name]
    shell = bpy.data.objects[shell_name]
    graph = bpy.context.evaluated_depsgraph_get()
    body_mesh = tooling_mesh(spring, graph)
    tool_mesh = tooling_mesh(shell, graph)
    # Bring only the seating gauge toward the aisle. The actual formed shell
    # continues behind the hairline down to the lowest point of the trim.
    for v in tool_mesh.vertices:
        v.co.y -= side * SETBACK_CM
    # A temporary face tag lets us roll only the new free edge left by the cut.
    marker = bpy.data.materials.new('R16 temporary seating gauge')
    body_mesh.materials.append(marker)
    tool_mesh.materials.clear()
    tool_mesh.materials.append(marker)
    for face in tool_mesh.polygons:
        face.material_index = 0
    fixture = bpy.data.objects.new('R16 temporary formed shell gauge', tool_mesh)
    bpy.context.scene.collection.objects.link(fixture)
    fixture.matrix_world = shell.matrix_world
    spring.modifiers.clear()
    spring.data = body_mesh
    cut = spring.modifiers.new('Return fitted to console die', 'BOOLEAN')
    cut.solver = 'EXACT'
    cut.operation = 'DIFFERENCE'
    cut.material_mode = 'TRANSFER'
    cut.object = fixture
    bpy.context.view_layer.update()
    cut_mesh = bpy.data.meshes.new_from_object(spring.evaluated_get(graph), depsgraph=graph,
                                               preserve_all_data_layers=True)
    spring.modifiers.clear()
    spring.data = cut_mesh
    bpy.data.objects.remove(fixture, do_unlink=True)
    bpy.data.meshes.remove(tool_mesh)
    bpy.data.meshes.remove(body_mesh)
    bm = bmesh.new()
    bm.from_mesh(cut_mesh)
    tag = cut_mesh.materials.find(marker.name)
    rim = [e for e in bm.edges if len(e.link_faces) == 2 and
           sum(f.material_index == tag for f in e.link_faces) == 1]
    if not rim:
        raise ValueError(f'No fitted rim on {name}')
    rolled = len(rim)
    bmesh.ops.bevel(bm, geom=rim, offset=EDGE_RADIUS_CM, segments=3, affect='EDGES', clamp_overlap=True)
    for f in bm.faces:
        f.material_index = 0
    if any(not e.is_manifold for e in bm.edges):
        raise ValueError(f'Open fitted spring {name}')
    bm.normal_update(); bm.to_mesh(cut_mesh); bm.free()
    while len(cut_mesh.materials)>1:
        cut_mesh.materials.pop(index=len(cut_mesh.materials)-1)
    bpy.data.materials.remove(marker)
    cut_mesh.update()
    cut_mesh.name = 'R16 | die-trimmed sill section '+('port' if side>0 else 'starboard')
    spring['r16_joint'] = shell_name
    spring['r16_die_setback_cm'] = SETBACK_CM
    spring['r16_rolled_edges'] = rolled
    return spring.name


def apply():
    return [trim(*joint) for joint in JOINTS]
