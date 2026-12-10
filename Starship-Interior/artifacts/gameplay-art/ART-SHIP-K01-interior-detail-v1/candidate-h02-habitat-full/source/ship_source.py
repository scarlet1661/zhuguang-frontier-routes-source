"""Kestrel hull geometry for one bay, read straight from the import source (no Blender needed).

Source (read-only):  Starship-Unreal-Lab/SourceData/import-manifest.json  +  SourceData/FBX/batch_*.fbx
Convention (checked for every part by the caller): a part's geometry node in its batch file is named after
the part id; raw vertex * (100, -100, 100) + part origin = ship centimetres, the frame of the manifest
bounding boxes (+X toward the nose, +Y starboard, Z up; a left-handed frame, as in the client).

select(x0, x1) returns every visual part and label whose manifest box overlaps the X range, so the same
call serves the habitat (-300..600), the hold and the service bay.
"""
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fbx_raw  # read-only binary FBX reader (float64), copied unchanged from the service-bay candidate

LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
SOURCE = LAB / "SourceData"
MANIFEST = SOURCE / "import-manifest.json"
RAW_TO_SHIP = np.array([100.0, -100.0, 100.0])


def manifest():
    return json.loads(MANIFEST.read_text(encoding="utf8"))


def select(doc, x0, x1, kinds=("parts", "labels")):
    """Rows whose manifest box overlaps [x0, x1] on X, in manifest order, tagged with their list."""
    rows = []
    for kind in kinds:
        for row in doc[kind]:
            if row["boundsMax"][0] >= x0 and row["boundsMin"][0] <= x1 and row.get("fbx"):
                rows.append(dict(row, list=kind))
    return rows


def _child(node, name):
    return [n for n in node[2] if n[0] == name]


def geometry(rows):
    """id -> dict(vertices (n,3) ship cm, triangles (m,3), slot (m,) index into row['slots'],
    normals (m,3,3) ship-frame corner normals or None). Winding is as stored in the file."""
    wanted = {r["id"]: r for r in rows}
    out = {}
    for batch in sorted({r["fbx"] for r in rows}):
        top = fbx_raw.parse_fbx(str(SOURCE / "FBX" / batch))
        objects = fbx_raw.find(top, "Objects")[0][2]
        links = [c[1] for c in fbx_raw.find(fbx_raw.find(top, "Connections")[0][2], "C")]
        material_name = {m[1][0]: m[1][1].split(b"\0")[0].decode() for m in fbx_raw.find(objects, "Material")}
        model_of = {}                                       # geometry uid -> model uid
        model_ids = {m[1][0] for m in fbx_raw.find(objects, "Model")}
        materials_of = {}                                   # model uid -> material names in connection order
        for link in links:
            child, parent = link[1], link[2]
            if parent in model_ids and child in material_name:
                materials_of.setdefault(parent, []).append(material_name[child])
            elif parent in model_ids:
                model_of[child] = parent
        for geo in fbx_raw.find(objects, "Geometry"):
            key = geo[1][1].split(b"\0")[0].decode()
            if key not in wanted or key in out:
                continue
            row = wanted[key]
            raw = np.asarray(_child(geo, "Vertices")[0][1][0], dtype="f8").reshape(-1, 3)
            index = np.asarray(_child(geo, "PolygonVertexIndex")[0][1][0], dtype="i8")
            if len(index) % 3 or np.any(index[2::3] >= 0) or np.any(index.reshape(-1, 3)[:, :2] < 0):
                raise ValueError(("Not a triangle list", key))
            tris = np.where(index < 0, -1 - index, index).reshape(-1, 3)
            slot = np.zeros(len(tris), dtype="i4")
            layer = _child(geo, "LayerElementMaterial")
            file_slots = materials_of.get(model_of.get(geo[1][0]), [])
            if layer:
                mapping = _child(layer[0], "MappingInformationType")[0][1][0]
                values = np.asarray(_child(layer[0], "Materials")[0][1][0], dtype="i4")
                slot[:] = values if mapping == b"ByPolygon" else values[0]
            normals = None
            layer = _child(geo, "LayerElementNormal")
            if layer and _child(layer[0], "MappingInformationType")[0][1][0] == b"ByPolygonVertex":
                values = np.asarray(_child(layer[0], "Normals")[0][1][0], dtype="f8").reshape(-1, 3)
                if _child(layer[0], "ReferenceInformationType")[0][1][0] == b"IndexToDirect":
                    values = values[np.asarray(_child(layer[0], "NormalsIndex")[0][1][0], dtype="i8")]
                normals = (values * [1.0, -1.0, 1.0]).reshape(-1, 3, 3)
            out[key] = dict(vertices=raw * RAW_TO_SHIP + row["origin"], triangles=tris, slot=slot,
                            normals=normals, fileSlots=file_slots)
    missing = sorted(set(wanted) - set(out))
    if missing:
        raise ValueError(("Parts without geometry in their batch file", missing[:8], len(missing)))
    return out


def box_difference(row, vertices):
    """Largest absolute difference (cm) between the manifest box of a row and the box of its vertices."""
    lo, hi = vertices.min(0), vertices.max(0)
    return float(max(np.abs(lo - row["boundsMin"]).max(), np.abs(hi - row["boundsMax"]).max()))
