"""Fingerprints of the base objects and materials of the open scene (everything not named C01 | ... or C01 stand-in | ...)."""
import hashlib
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

NEW = ("C01 |", "C01 stand-in |", "C01 kit |")


def fingerprint():
    out = {}
    for obj in bpy.data.objects:
        if obj.name.startswith(NEW):
            continue
        digest = hashlib.sha256()
        digest.update(repr([round(v, 6) for row in obj.matrix_world for v in row]).encode())
        digest.update(repr((obj.type, obj.hide_render, obj.hide_viewport, [c.name for c in obj.users_collection])).encode())
        if obj.type == "MESH":
            mesh = obj.data
            co = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", co)
            digest.update(co.tobytes())
            idx = np.empty(len(mesh.loops), dtype=np.int32)
            mesh.loops.foreach_get("vertex_index", idx)
            digest.update(idx.tobytes())
            mats = np.empty(len(mesh.polygons), dtype=np.int32)
            mesh.polygons.foreach_get("material_index", mats)
            digest.update(mats.tobytes())
            digest.update(repr([m.name if m else None for m in mesh.materials]).encode())
        out[obj.name] = digest.hexdigest()
    return out


def materials_print():
    out = {}
    for m in bpy.data.materials:
        digest = hashlib.sha256()
        if m.node_tree:
            for node in m.node_tree.nodes:
                for socket in node.inputs:
                    if hasattr(socket, "default_value"):
                        value = socket.default_value
                        try:
                            value = [round(v, 6) for v in value]
                        except TypeError:
                            value = round(value, 6) if isinstance(value, float) else value
                        digest.update(repr((node.name, socket.name, value)).encode())
        out[m.name] = digest.hexdigest()
    return out
