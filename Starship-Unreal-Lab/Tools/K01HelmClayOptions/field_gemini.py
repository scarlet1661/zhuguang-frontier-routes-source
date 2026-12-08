"""Bind the two checked Gemini coating bakes to the original K-01 cockpit objects."""
import json
from pathlib import Path

import bpy
from mathutils.kdtree import KDTree


BAKE = Path(__file__).resolve().parents[3] / "交付包/Antigravity-逐光美术/机械样件-红隼实物涂层往返"


def vertex_deviation(first, second):
    tree = KDTree(len(second.vertices))
    for vertex in second.vertices:
        tree.insert(vertex.co, vertex.index)
    tree.balance()
    return max(tree.find(v.co)[2] for v in first.vertices)


def coating_material(part):
    material = bpy.data.materials.new("K01 | " + part["slug"] + " baked coating")
    material.use_nodes = True
    nodes, link = material.node_tree.nodes, material.node_tree.links.new
    surface = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    maps = {}
    for channel, relative_path in part["textures"].items():
        node = nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(BAKE / relative_path), check_existing=True)
        node.image.colorspace_settings.name = "sRGB" if channel == "BaseColor_sRGB" else "Non-Color"
        node.image.pack()
        maps[channel] = node.outputs["Color"]
    link(maps["BaseColor_sRGB"], surface.inputs["Base Color"])
    orm = nodes.new("ShaderNodeSeparateColor")
    link(maps["ORM_Linear_R_AO_G_Rough_B_Met"], orm.inputs["Color"])
    link(orm.outputs["Green"], surface.inputs["Roughness"])
    link(orm.outputs["Blue"], surface.inputs["Metallic"])
    # Gemini's native Unreal bake is DirectX tangent space; Blender expects +Y.
    split = nodes.new("ShaderNodeSeparateColor")
    join = nodes.new("ShaderNodeCombineColor")
    invert = nodes.new("ShaderNodeMath")
    invert.operation = "SUBTRACT"
    invert.inputs[0].default_value = 1
    link(maps["Normal_DirectX_NegY_Linear"], split.inputs["Color"])
    link(split.outputs["Green"], invert.inputs[1])
    link(invert.outputs[0], join.inputs["Green"])
    for channel in ("Red", "Blue"):
        link(split.outputs[channel], join.inputs[channel])
    normal = nodes.new("ShaderNodeNormalMap")
    link(join.outputs[0], normal.inputs["Color"])
    link(normal.outputs[0], surface.inputs["Normal"])
    return material


def build():
    sources = json.loads((BAKE / "mapping_manifest.json").read_bytes())
    report = {}
    for part in sources["parts"]:
        slug = part["slug"]
        target = bpy.context.scene.objects[part["source_object_name"]]
        if target.get("field_gemini_surface") == slug:
            report[slug] = {"reused": True}
            continue
        manifest = json.loads((BAKE / "parts" / slug / "bake_set_manifest.json").read_bytes())
        slots = [m.name.removesuffix(".001") for m in target.data.materials]
        expected = [slot["name"].removesuffix(".001") for slot in manifest["material_slots"]]
        if slots != expected or target.data.shape_keys:
            raise ValueError(f"Coating no longer matches the selected part {target.name}: {slots}")
        objects_before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(BAKE / part["isolated_mesh_glb"]))
        imported = set(bpy.data.objects) - objects_before
        try:
            donor, = [obj for obj in imported if obj.type == "MESH"]
            mesh = donor.data
            deps = bpy.context.evaluated_depsgraph_get()
            original = target.evaluated_get(deps).data
            # Both are in object-local centimetres. The original Object remains in its
            # parent hierarchy, with its own transform, animation and visibility.
            deviation = max(vertex_deviation(original, mesh), vertex_deviation(mesh, original))
            if deviation > .001 or not mesh.uv_layers.active:
                raise ValueError(f"Coating topology no longer fits {target.name}: {deviation} cm")
            original.calc_loop_triangles()
            mesh.calc_loop_triangles()
            old_area = sum(triangle.area for triangle in original.loop_triangles)
            new_area = sum(triangle.area for triangle in mesh.loop_triangles)
            if abs(new_area - old_area) > old_area * .001:
                raise ValueError(f"Coating surface area mismatch for {target.name}")
            material = coating_material(part)
            # The seat donor already carries the original evaluated bevel and normals.
            # Re-applying that bevel to triangulated geometry would change the lip.
            if [mod.type for mod in target.modifiers] != manifest["source_modifiers_evaluated"]:
                raise ValueError(f"Unexpected modifier stack on {target.name}")
            target.modifiers.clear()
            target.data = mesh
            mesh.materials.clear()
            mesh.materials.append(material)
            target["field_gemini_surface"] = slug
            report[slug] = {"object": target.name, "vertexDeviationCm": deviation,
                            "surfaceAreaChangeFraction": (new_area - old_area) / old_area,
                            "uv": mesh.uv_layers.active.name, "imagesPacked": 3,
                            "parent": target.parent.name if target.parent else None}
        finally:
            for obj in imported:
                bpy.data.objects.remove(obj, do_unlink=True)
    return report
