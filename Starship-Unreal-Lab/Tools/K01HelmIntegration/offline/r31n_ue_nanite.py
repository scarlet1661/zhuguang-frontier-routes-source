"""UE editor script for the native-r31n Nanite pilot: K01_NANITE_MODE=apply edits, =readback only reads.

Runs only inside the private native-r31n host. apply enables the Nanite usage on the five opaque parent
materials and Nanite (position precision 5, keep 100 %, fallback 100 %) on three all-opaque modules.
readback is run in a fresh process and writes what the saved assets hold.
"""
import json
import os
from pathlib import Path

import unreal as U

out = Path(os.environ["K01_NATIVE_OUT"])
mode = os.environ["K01_NANITE_MODE"]
if out.name != "native-r31n" or Path(U.Paths.convert_relative_path_to_full(U.Paths.project_dir())).resolve() != (out / "host").resolve():
    raise RuntimeError("Expected the private native-r31n project")
PILOT = ["K01 | removable headrest and load shell", "K01 line | foot controls",
         "Cabin | lining, side services and window header"]
PARENTS = ["M_Cabin_Coat", "M_Cabin_CoatB", "M_Cabin_CoatBON", "M_Cabin_CoatN", "M_Cabin_Fabric"]
E = U.EditorAssetLibrary
try:
    editor = U.get_editor_subsystem(U.StaticMeshEditorSubsystem)
except Exception:
    editor = None
editor = editor or U.get_default_object(U.StaticMeshEditorSubsystem)
modules = {m["name"]: m["asset"] for m in json.loads((out / "runtime.json").read_bytes())["modules"]}
FIELDS = ("enabled", "explicit_tangents", "lerp_u_vs", "position_precision", "normal_precision", "tangent_precision",
          "keep_percent_triangles", "trim_relative_error", "generate_fallback", "fallback_target",
          "fallback_percent_triangles", "fallback_relative_error", "max_edge_length_factor")


def settings(ns):
    row = {}
    for key in FIELDS:
        try:
            value = ns.get_editor_property(key)
        except Exception as error:  # property spelling differs in this engine; recorded, not hidden
            row[key] = "unreadable: " + str(error)[:80]
            continue
        row[key] = value if isinstance(value, (bool, int, float)) else str(value)
    return row


materials = []
for name in PARENTS:
    mat = E.load_asset("/Game/K01HelmNative/Materials/" + name)
    if not isinstance(mat, U.Material) or mat.get_editor_property("blend_mode") != U.BlendMode.BLEND_OPAQUE:
        raise RuntimeError(("Not an opaque parent material", name))
    before = bool(mat.get_editor_property("used_with_nanite"))
    if mode == "apply":
        mat.set_editor_property("used_with_nanite", True)
        U.MaterialEditingLibrary.recompile_material(mat)
        if not E.save_loaded_asset(mat, False):
            raise RuntimeError(("Material was not saved", name))
    materials.append(dict(material=name, usedWithNaniteBefore=before,
                          usedWithNanite=bool(mat.get_editor_property("used_with_nanite")),
                          blendMode=str(mat.get_editor_property("blend_mode")),
                          twoSided=bool(mat.get_editor_property("two_sided"))))

meshes = []
for name in PILOT:
    sm = E.load_asset(modules[name])
    if not isinstance(sm, U.StaticMesh):
        raise RuntimeError(modules[name])
    slots = sm.get_editor_property("static_materials")
    parents = []
    for i in range(len(slots)):
        base = sm.get_material(i).get_base_material()
        if base.get_name() not in PARENTS:
            raise RuntimeError(("Pilot mesh has a slot outside the five opaque parents", name, i, base.get_name()))
        parents.append(base.get_name())
    before = settings(sm.get_editor_property("nanite_settings"))
    counts = dict(trianglesLod0=sm.get_num_triangles(0), vertsLod0=editor.get_number_verts(sm, 0),
                  sectionsLod0=sm.get_num_sections(0), lods=sm.get_num_lods())
    if mode == "apply":
        ns = sm.get_editor_property("nanite_settings")
        ns.set_editor_property("enabled", True)
        ns.set_editor_property("position_precision", 5)
        ns.set_editor_property("keep_percent_triangles", 1.0)
        ns.set_editor_property("fallback_target", U.NaniteFallbackTarget.PERCENT_TRIANGLES)
        ns.set_editor_property("fallback_percent_triangles", 1.0)
        editor.set_nanite_settings(sm, ns, True)
        if not E.save_loaded_asset(sm, False):
            raise RuntimeError(("Mesh was not saved", name))
    box = sm.get_bounding_box()
    meshes.append(dict(name=name, asset=modules[name], slots=len(slots), slotParents=sorted(set(parents)),
                       settingsBefore=before, settings=settings(sm.get_editor_property("nanite_settings")),
                       before=counts, trianglesLod0=sm.get_num_triangles(0), vertsLod0=editor.get_number_verts(sm, 0),
                       sectionsLod0=sm.get_num_sections(0), lods=sm.get_num_lods(),
                       boundsUE=[[v.x, v.y, v.z] for v in (box.min, box.max)]))

passed = (all(m["usedWithNanite"] for m in materials)
          and all(m["settings"]["enabled"] is True and m["settings"]["position_precision"] == 5
                  and m["settings"]["keep_percent_triangles"] == 1.0
                  and m["settings"]["fallback_percent_triangles"] == 1.0
                  and "PERCENT_TRIANGLES" in m["settings"]["fallback_target"] for m in meshes))
report = dict(passed=passed, mode=mode, engine=U.SystemLibrary.get_engine_version(), materials=materials, meshes=meshes)
(out / ("nanite-applied.json" if mode == "apply" else "nanite-readback.json")).write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
if not passed:
    raise RuntimeError("Nanite pilot settings did not read back")
print("NANITE_PILOT", mode, passed)
