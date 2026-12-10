#!/usr/bin/env python3
"""Reusable offline CLI triangle-mesh validator for K-01 Galley H06R3 / H07 / H07R2.

Coordinate convention: UE ship-local cm (+X fore, +Y starboard, +Z up).
Blender -> glTF -> UE cm: UE_X = +gx*100, UE_Y = +gz*100, UE_Z = +gy*100.

Usage:
  python galley_fit_h07_validator.py --target H06R3 --out results.json
  python galley_fit_h07_validator.py --target H07   --out results_h07.json
  python galley_fit_h07_validator.py --target H07R2 --out results_h07r2.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path
from typing import Any


# Protected countertop & structural neighbor parts that must NEVER be retired by galley trim packs
PROTECTED_NEIGHBOR_PARTS: dict[str, str] = {
    "part_00162": "port galley lower cabinet carcass",
    "part_00163": "rear countertop slab behind sink",
    "part_00164": "front countertop lip overhanging aisle",
    "part_00165": "fore countertop slab right of sink",
    "part_00166": "aft countertop slab left of sink",
    "part_00172": "upper cabinet carcass",
    "part_00178": "induction cooktop",
    "part_01331": "sink drain strainer",
    "part_01415": "round towel bar (retained live)",
    "part_02253": "original ceiling panel",
    "part_02376": "port wall panel behind galley",
}

EXPECTED_MODULE_PREFIXES = {
    "cookware": "SM_Cookware",
    "mixer": "SM_Mixer",
    "basin_roll_mat": "SM_Basin_roll_mat",
    "galley_dry_dock": "SM_Galley_dry_dock",
    "scullery": "SM_Scullery",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def ue_rotator_matrix(pitch_deg: float, yaw_deg: float, roll_deg: float) -> tuple[tuple[float, float, float], ...]:
    sp, cp = math.sin(math.radians(pitch_deg)), math.cos(math.radians(pitch_deg))
    sy, cy = math.sin(math.radians(yaw_deg)), math.cos(math.radians(yaw_deg))
    sr, cr = math.sin(math.radians(roll_deg)), math.cos(math.radians(roll_deg))
    return (
        (cp * cy, cp * sy, sp),
        (sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp),
        (-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp),
    )


def load_geometry_json_meshes(path: Path) -> dict[str, dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for it in raw.get("items", []):
        qid = it.get("queryId")
        flat = it.get("lod0VerticesLocalCm") or []
        raw_idx = it.get("lod0Indices") or []
        if not qid or not flat or not raw_idx:
            continue
        tf = it.get("shipRelativeTransform") or {}
        loc = tf.get("locationCm", [0.0, 0.0, 0.0])
        rot = tf.get("rotationDeg", [0.0, 0.0, 0.0])
        scl = tf.get("scale3D", [1.0, 1.0, 1.0])
        m = ue_rotator_matrix(rot[0], rot[1], rot[2])
        verts: list[tuple[float, float, float]] = []
        for i in range(0, len(flat), 3):
            lx, ly, lz = flat[i] * scl[0], flat[i + 1] * scl[1], flat[i + 2] * scl[2]
            wx = lx * m[0][0] + ly * m[1][0] + lz * m[2][0] + loc[0]
            wy = lx * m[0][1] + ly * m[1][1] + lz * m[2][1] + loc[1]
            wz = lx * m[0][2] + ly * m[1][2] + lz * m[2][2] + loc[2]
            verts.append((wx, wy, wz))
        tris: list[tuple[int, int, int]] = []
        nv = len(verts)
        for i in range(0, len(raw_idx) - 2, 3):
            a, b, c = raw_idx[i], raw_idx[i + 1], raw_idx[i + 2]
            if 0 <= a < nv and 0 <= b < nv and 0 <= c < nv:
                tris.append((a, b, c))
        xs, ys, zs = [v[0] for v in verts], [v[1] for v in verts], [v[2] for v in verts]
        out[qid] = {
            "id": qid,
            "source": path.parent.name + "/geometry.json",
            "verts": verts,
            "tris": tris,
            "boundsCm": [[min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]],
        }
    return out


def load_glb_meshes(glb_path: Path, axis_mode: str = "ue_ship_cm") -> dict[str, dict[str, Any]]:
    """Parse GLB meshes into UE ship-local cm (+X fore, +Y starboard, +Z up).

    axis_mode="ue_ship_cm" (default): UE = (+gx*100, +gz*100, +gy*100)
    axis_mode="bad_no_yz_swap":       BUGGY = (+gx*100, +gy*100, +gz*100) (for negative tests)
    axis_mode="bad_flip_y":           BUGGY = (+gx*100, -gz*100, +gy*100) (for negative tests)
    """
    data = glb_path.read_bytes()
    magic, _ver, _length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF":
        raise ValueError(f"Not a GLB file: {glb_path}")
    off = 12
    jlen, _ = struct.unpack_from("<II", data, off)
    meta = json.loads(data[off + 8 : off + 8 + jlen].decode("utf-8"))
    off += 8 + jlen
    blen, _ = struct.unpack_from("<II", data, off)
    bin_data = data[off + 8 : off + 8 + blen]

    comp_fmt = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4)}
    out: dict[str, dict[str, Any]] = {}
    for m in meta.get("meshes", []):
        name = m.get("name", "")
        verts: list[tuple[float, float, float]] = []
        tris: list[tuple[int, int, int]] = []
        for prim in m.get("primitives", []):
            base = len(verts)
            acc = meta["accessors"][prim["attributes"]["POSITION"]]
            bv = meta["bufferViews"][acc["bufferView"]]
            boff = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            stride = bv.get("byteStride", 12)
            for i in range(acc["count"]):
                gx, gy, gz = struct.unpack_from("<fff", bin_data, boff + i * stride)
                if axis_mode == "ue_ship_cm":
                    verts.append((gx * 100.0, gz * 100.0, gy * 100.0))
                elif axis_mode == "bad_no_yz_swap":
                    verts.append((gx * 100.0, gy * 100.0, gz * 100.0))
                elif axis_mode == "bad_flip_y":
                    verts.append((gx * 100.0, -gz * 100.0, gy * 100.0))
                else:
                    raise ValueError(f"Unknown axis_mode: {axis_mode}")
            if "indices" in prim:
                iacc = meta["accessors"][prim["indices"]]
                ibv = meta["bufferViews"][iacc["bufferView"]]
                ioff = ibv.get("byteOffset", 0) + iacc.get("byteOffset", 0)
                fmt, sz = comp_fmt[iacc["componentType"]]
                idxs = [struct.unpack_from("<" + fmt, bin_data, ioff + k * sz)[0] for k in range(iacc["count"])]
                for k in range(0, len(idxs) - 2, 3):
                    tris.append((base + idxs[k], base + idxs[k + 1], base + idxs[k + 2]))
            else:
                for k in range(0, acc["count"] - 2, 3):
                    tris.append((base + k, base + k + 1, base + k + 2))
        if not verts:
            continue
        xs, ys, zs = [v[0] for v in verts], [v[1] for v in verts], [v[2] for v in verts]
        out[name] = {
            "id": name,
            "source": glb_path.parent.name + "/K01-helm.glb",
            "verts": verts,
            "tris": tris,
            "boundsCm": [[min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]],
        }
    return out


def point_to_triangle_dist_sq(
    p: tuple[float, float, float],
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    c: tuple[float, float, float],
) -> float:
    abx, aby, abz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    acx, acy, acz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    apx, apy, apz = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    d1 = abx * apx + aby * apy + abz * apz
    d2 = acx * apx + acy * apy + acz * apz
    if d1 <= 0.0 and d2 <= 0.0:
        return apx * apx + apy * apy + apz * apz
    bpx, bpy, bpz = p[0] - b[0], p[1] - b[1], p[2] - b[2]
    d3 = abx * bpx + aby * bpy + abz * bpz
    d4 = acx * bpx + acy * bpy + acz * bpz
    if d3 >= 0.0 and d4 <= d3:
        return bpx * bpx + bpy * bpy + bpz * bpz
    vc = d1 * d4 - d3 * d2
    if vc <= 0.0 and d1 >= 0.0 and d3 <= 0.0:
        v = d1 / (d1 - d3)
        qx, qy, qz = a[0] + v * abx - p[0], a[1] + v * aby - p[1], a[2] + v * abz - p[2]
        return qx * qx + qy * qy + qz * qz
    cpx, cpy, cpz = p[0] - c[0], p[1] - c[1], p[2] - c[2]
    d5 = abx * cpx + aby * cpy + abz * cpz
    d6 = acx * cpx + acy * cpy + acz * cpz
    if d6 >= 0.0 and d5 <= d6:
        return cpx * cpx + cpy * cpy + cpz * cpz
    vb = d5 * d2 - d1 * d6
    if vb <= 0.0 and d2 >= 0.0 and d6 <= 0.0:
        w = d2 / (d2 - d6)
        qx, qy, qz = a[0] + w * acx - p[0], a[1] + w * acy - p[1], a[2] + w * acz - p[2]
        return qx * qx + qy * qy + qz * qz
    va = d3 * d6 - d5 * d4
    if va <= 0.0 and (d4 - d3) >= 0.0 and (d5 - d6) >= 0.0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        qx, qy, qz = b[0] + w * (c[0] - b[0]) - p[0], b[1] + w * (c[1] - b[1]) - p[1], b[2] + w * (c[2] - b[2]) - p[2]
        return qx * qx + qy * qy + qz * qz
    denom = 1.0 / (va + vb + vc)
    v, w = vb * denom, vc * denom
    qx = a[0] + abx * v + acx * w - p[0]
    qy = a[1] + aby * v + acy * w - p[1]
    qz = a[2] + abz * v + acz * w - p[2]
    return qx * qx + qy * qy + qz * qz


def seg_tri_intersect(
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    v0: tuple[float, float, float],
    v1: tuple[float, float, float],
    v2: tuple[float, float, float],
    eps: float = 1e-4,
) -> bool:
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    e1x, e1y, e1z = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    e2x, e2y, e2z = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    hx, hy, hz = dy * e2z - dz * e2y, dz * e2x - dx * e2z, dx * e2y - dy * e2x
    a = e1x * hx + e1y * hy + e1z * hz
    if abs(a) < 1e-9:
        return False
    f = 1.0 / a
    sx, sy, sz = p0[0] - v0[0], p0[1] - v0[1], p0[2] - v0[2]
    u = f * (sx * hx + sy * hy + sz * hz)
    if u <= eps or u >= 1.0 - eps:
        return False
    qx, qy, qz = sy * e1z - sz * e1y, sz * e1x - sx * e1z, sx * e1y - sy * e1x
    v = f * (dx * qx + dy * qy + dz * qz)
    if v <= eps or u + v >= 1.0 - eps:
        return False
    t = f * (e2x * qx + e2y * qy + e2z * qz)
    return eps < t < 1.0 - eps


def vertical_down_ray_hit_z(
    x: float, y: float, z_start: float, mesh: dict[str, Any]
) -> float | None:
    """Cast a vertical -Z ray from (x, y, z_start) and return the highest hit Z <= z_start."""
    verts, tris = mesh["verts"], mesh["tris"]
    best_z: float | None = None
    for ia, ib, ic in tris:
        a, b, c = verts[ia], verts[ib], verts[ic]
        if (x < min(a[0], b[0], c[0]) or x > max(a[0], b[0], c[0])
            or y < min(a[1], b[1], c[1]) or y > max(a[1], b[1], c[1])):
            continue
        # 2D barycentric in XY
        v0x, v0y = b[0] - a[0], b[1] - a[1]
        v1x, v1y = c[0] - a[0], c[1] - a[1]
        v2x, v2y = x - a[0], y - a[1]
        denom = v0x * v1y - v1x * v0y
        if abs(denom) < 1e-9:
            continue
        u = (v2x * v1y - v1x * v2y) / denom
        v = (v0x * v2y - v2x * v0y) / denom
        if u >= -1e-6 and v >= -1e-6 and (u + v) <= 1.0 + 1e-6:
            hz = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
            if hz <= z_start + 1e-3 and (best_z is None or hz > best_z):
                best_z = hz
    return round(best_z, 3) if best_z is not None else None


def filter_region(
    mesh: dict[str, Any], region: tuple[list[float], list[float]] | None
) -> tuple[list[tuple[float, float, float]], list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]]:
    verts, tris = mesh["verts"], mesh["tris"]
    tri_coords = []
    uniq_v = []
    seen = set()
    for ia, ib, ic in tris:
        va, vb, vc = verts[ia], verts[ib], verts[ic]
        if region is not None:
            rmin, rmax = region
            if (max(va[0], vb[0], vc[0]) < rmin[0] or min(va[0], vb[0], vc[0]) > rmax[0]
                or max(va[1], vb[1], vc[1]) < rmin[1] or min(va[1], vb[1], vc[1]) > rmax[1]
                or max(va[2], vb[2], vc[2]) < rmin[2] or min(va[2], vb[2], vc[2]) > rmax[2]):
                continue
        tri_coords.append((va, vb, vc))
        for p in (va, vb, vc):
            k = (int(round(p[0] * 100.0)), int(round(p[1] * 100.0)), int(round(p[2] * 100.0)))
            if k not in seen:
                seen.add(k)
                uniq_v.append(p)
    return (uniq_v, tri_coords)


def evaluate_pair(
    mesh_a: dict[str, Any],
    mesh_b: dict[str, Any],
    region: tuple[list[float], list[float]] | None = None,
    expect_contact: bool = False,
    contact_tol_cm: float = 0.08,
    max_gap_cm: float = 0.25,
) -> dict[str, Any]:
    va_u, ta = filter_region(mesh_a, region)
    vb_u, tb = filter_region(mesh_b, region)
    if not ta or not tb:
        return {
            "meshA": mesh_a["id"],
            "meshB": mesh_b["id"],
            "trisAInRegion": len(ta),
            "trisBInRegion": len(tb),
            "minDistCm": None,
            "crossingTriPairs": 0,
            "classification": "no_geometry_in_region",
        }

    ax0, ay0, az0 = min(p[0] for p in va_u), min(p[1] for p in va_u), min(p[2] for p in va_u)
    ax1, ay1, az1 = max(p[0] for p in va_u), max(p[1] for p in va_u), max(p[2] for p in va_u)
    bx0, by0, bz0 = min(p[0] for p in vb_u), min(p[1] for p in vb_u), min(p[2] for p in vb_u)
    bx1, by1, bz1 = max(p[0] for p in vb_u), max(p[1] for p in vb_u), max(p[2] for p in vb_u)

    adx = max(bx0 - ax1, 0.0, ax0 - bx1)
    ady = max(by0 - ay1, 0.0, ay0 - by1)
    adz = max(bz0 - az1, 0.0, az0 - bz1)
    aabb_lb = math.sqrt(adx * adx + ady * ady + adz * adz)
    margin = aabb_lb + 3.0

    near_ta = [
        t for t in ta
        if not (max(t[0][0], t[1][0], t[2][0]) < bx0 - margin or min(t[0][0], t[1][0], t[2][0]) > bx1 + margin
                or max(t[0][1], t[1][1], t[2][1]) < by0 - margin or min(t[0][1], t[1][1], t[2][1]) > by1 + margin
                or max(t[0][2], t[1][2], t[2][2]) < bz0 - margin or min(t[0][2], t[1][2], t[2][2]) > bz1 + margin)
    ] or ta
    near_tb = [
        t for t in tb
        if not (max(t[0][0], t[1][0], t[2][0]) < ax0 - margin or min(t[0][0], t[1][0], t[2][0]) > ax1 + margin
                or max(t[0][1], t[1][1], t[2][1]) < ay0 - margin or min(t[0][1], t[1][1], t[2][1]) > ay1 + margin
                or max(t[0][2], t[1][2], t[2][2]) < az0 - margin or min(t[0][2], t[1][2], t[2][2]) > az1 + margin)
    ] or tb
    near_va = [p for p in va_u if bx0 - margin <= p[0] <= bx1 + margin and by0 - margin <= p[1] <= by1 + margin and bz0 - margin <= p[2] <= bz1 + margin] or va_u
    near_vb = [p for p in vb_u if ax0 - margin <= p[0] <= ax1 + margin and ay0 - margin <= p[1] <= ay1 + margin and az0 - margin <= p[2] <= az1 + margin] or vb_u

    best_d2 = 1e18
    best_pt = None
    for p in near_va[::max(1, len(near_va) // 1500)]:
        for t in near_tb[::max(1, len(near_tb) // 2000)]:
            d2 = point_to_triangle_dist_sq(p, t[0], t[1], t[2])
            if d2 < best_d2:
                best_d2, best_pt = d2, p
    for p in near_vb[::max(1, len(near_vb) // 1500)]:
        for t in near_ta[::max(1, len(near_ta) // 2000)]:
            d2 = point_to_triangle_dist_sq(p, t[0], t[1], t[2])
            if d2 < best_d2:
                best_d2, best_pt = d2, p

    min_dist = round(math.sqrt(best_d2), 4)

    crossings = 0
    cross_sample = None
    if aabb_lb <= 0.05:
        ov_ta = [
            (t, (min(t[0][0], t[1][0], t[2][0]), min(t[0][1], t[1][1], t[2][1]), min(t[0][2], t[1][2], t[2][2])),
             (max(t[0][0], t[1][0], t[2][0]), max(t[0][1], t[1][1], t[2][1]), max(t[0][2], t[1][2], t[2][2])))
            for t in near_ta
            if not (max(t[0][0], t[1][0], t[2][0]) < bx0 or min(t[0][0], t[1][0], t[2][0]) > bx1
                    or max(t[0][1], t[1][1], t[2][1]) < by0 or min(t[0][1], t[1][1], t[2][1]) > by1
                    or max(t[0][2], t[1][2], t[2][2]) < bz0 or min(t[0][2], t[1][2], t[2][2]) > bz1)
        ]
        ov_tb = [
            (t, (min(t[0][0], t[1][0], t[2][0]), min(t[0][1], t[1][1], t[2][1]), min(t[0][2], t[1][2], t[2][2])),
             (max(t[0][0], t[1][0], t[2][0]), max(t[0][1], t[1][1], t[2][1]), max(t[0][2], t[1][2], t[2][2])))
            for t in near_tb
            if not (max(t[0][0], t[1][0], t[2][0]) < ax0 or min(t[0][0], t[1][0], t[2][0]) > ax1
                    or max(t[0][1], t[1][1], t[2][1]) < ay0 or min(t[0][1], t[1][1], t[2][1]) > ay1
                    or max(t[0][2], t[1][2], t[2][2]) < az0 or min(t[0][2], t[1][2], t[2][2]) > az1)
        ]
        for t1, mn1, mx1 in ov_ta[::max(1, len(ov_ta) // 1200)]:
            for t2, mn2, mx2 in ov_tb[::max(1, len(ov_tb) // 1200)]:
                if mx1[0] < mn2[0] or mn1[0] > mx2[0] or mx1[1] < mn2[1] or mn1[1] > mx2[1] or mx1[2] < mn2[2] or mn1[2] > mx2[2]:
                    continue
                if (seg_tri_intersect(t1[0], t1[1], t2[0], t2[1], t2[2])
                    or seg_tri_intersect(t1[1], t1[2], t2[0], t2[1], t2[2])
                    or seg_tri_intersect(t1[2], t1[0], t2[0], t2[1], t2[2])
                    or seg_tri_intersect(t2[0], t2[1], t1[0], t1[1], t1[2])
                    or seg_tri_intersect(t2[1], t2[2], t1[0], t1[1], t1[2])
                    or seg_tri_intersect(t2[2], t2[0], t1[0], t1[1], t1[2])):
                    crossings += 1
                    if cross_sample is None:
                        cross_sample = [
                            round((t1[0][0] + t1[1][0] + t1[2][0]) / 3.0, 2),
                            round((t1[0][1] + t1[1][1] + t1[2][1]) / 3.0, 2),
                            round((t1[0][2] + t1[1][2] + t1[2][2]) / 3.0, 2),
                        ]

    if crossings > 0:
        cls = "visual_interpenetration"
    elif expect_contact:
        cls = "normal_mounting_contact" if min_dist <= contact_tol_cm else ("tight_seam_gap" if min_dist <= max_gap_cm else "gap_or_floating")
    else:
        cls = "normal_mounting_contact" if min_dist <= contact_tol_cm else "clearance_ok"

    return {
        "meshA": mesh_a["id"],
        "meshB": mesh_b["id"],
        "trisAInRegion": len(ta),
        "trisBInRegion": len(tb),
        "minDistCm": min_dist,
        "closestPointCm": [round(c, 2) for c in best_pt] if best_pt else None,
        "crossingTriPairs": crossings,
        "crossingSampleCm": cross_sample,
        "classification": cls,
    }


def extract_burner_rings(cooktop_mesh: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract actual XY centers and diameters of burner rings on part_00178 top surface."""
    top_v = [p for p in cooktop_mesh["verts"] if p[2] > 108.95]
    clusters: list[list[tuple[float, float, float]]] = []
    for p in top_v:
        placed = False
        for cl in clusters:
            if any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < 16.0 for q in cl):
                cl.append(p)
                placed = True
                break
        if not placed:
            clusters.append([p])
    merged = True
    while merged:
        merged = False
        for i in range(len(clusters)):
            for j in range(i + 1, len(clusters)):
                if any((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < 25.0 for p in clusters[i] for q in clusters[j]):
                    clusters[i].extend(clusters[j])
                    clusters.pop(j)
                    merged = True
                    break
            if merged:
                break
    rings = []
    for cl in clusters:
        xs, ys = [p[0] for p in cl], [p[1] for p in cl]
        dx, dy = max(xs) - min(xs), max(ys) - min(ys)
        if 8.0 < dx < 30.0 and 8.0 < dy < 30.0:
            rings.append(
                {
                    "centerXYCm": [round((min(xs) + max(xs)) / 2.0, 2), round((min(ys) + max(ys)) / 2.0, 2)],
                    "diameterCm": [round(dx, 2), round(dy, 2)],
                    "vertexCount": len(cl),
                }
            )
    rings.sort(key=lambda r: -r["diameterCm"][0])
    return rings


def extract_spout_tip(mixer_mesh: dict[str, Any]) -> tuple[float, float, float]:
    """Find the spout discharge tip (+Y forward-most downward nozzle above Z > 118 cm)."""
    high = [p for p in mixer_mesh["verts"] if p[2] > 118.0]
    if not high:
        raise ValueError(f"No vertices above Z=118 cm in mixer mesh {mixer_mesh['id']}")
    max_y = max(p[1] for p in high)
    tip_band = [p for p in high if p[1] >= max_y - 3.0]
    min_z = min(p[2] for p in tip_band)
    nozzle = [p for p in tip_band if p[2] <= min_z + 1.0]
    return (
        round(sum(p[0] for p in nozzle) / len(nozzle), 3),
        round(sum(p[1] for p in nozzle) / len(nozzle), 3),
        round(min_z, 3),
    )


def audit_retire_list(retire_ids: list[str], glb_mesh_names: set[str]) -> dict[str, Any]:
    retire_set = set(retire_ids)
    improperly_retired = [
        {"partId": pid, "role": role}
        for pid, role in PROTECTED_NEIGHBOR_PARTS.items()
        if pid in retire_set
    ]
    has_cookware = any(n.startswith(EXPECTED_MODULE_PREFIXES["cookware"]) for n in glb_mesh_names)
    has_mixer = any(n.startswith(EXPECTED_MODULE_PREFIXES["mixer"]) for n in glb_mesh_names)

    visibility_warnings = []
    if has_cookware and "part_00179" not in retire_set:
        visibility_warnings.append("Cookware module present in GLB, but original pot part_00179 is NOT retired (double-mesh risk).")
    if has_mixer and "part_01332" not in retire_set:
        visibility_warnings.append("Mixer module present in GLB, but original faucet part_01332 is NOT retired (double-mesh risk).")
    if (not has_cookware) and ("part_00179" in retire_set):
        visibility_warnings.append("part_00179 is retired without a Cookware replacement module.")
    if (not has_mixer) and ("part_01332" in retire_set):
        visibility_warnings.append("part_01332 is retired without a Mixer replacement module.")

    return {
        "retiredParts": retire_ids,
        "retiredCount": len(retire_ids),
        "protectedNeighborsChecked": len(PROTECTED_NEIGHBOR_PARTS),
        "improperlyRetiredProtectedParts": improperly_retired,
        "visibilityWarnings": visibility_warnings,
        "passed": (len(improperly_retired) == 0 and len(visibility_warnings) == 0),
    }


def find_glb_module(glb_meshes: dict[str, dict[str, Any]], prefix: str) -> dict[str, Any] | None:
    for name, m in sorted(glb_meshes.items()):
        if name.startswith(prefix):
            return m
    return None


def validate_galley_h07(
    workspace_root: Path,
    target: str = "H06R3",
    pack_dir_override: Path | None = None,
    axis_mode: str = "ue_ship_cm",
) -> dict[str, Any]:
    lab = workspace_root / "Starship-Unreal-Lab"
    utensil_path = lab / "Automation/Evidence/K01Interior1032/utensil-M02R2-H06R3-C02/geometry.json"
    pack_dir = pack_dir_override if pack_dir_override is not None else (lab / "Automation/Evidence/K01Interior1032" / target)

    if not pack_dir.exists() or not (pack_dir / "K01-helm.glb").exists() or not (pack_dir / "spec.json").exists():
        raise FileNotFoundError(f"Target pack '{target}' not found or incomplete at {pack_dir}")

    spec = json.loads((pack_dir / "spec.json").read_text(encoding="utf-8"))
    utensil_meshes = load_geometry_json_meshes(utensil_path)
    glb_meshes = load_glb_meshes(pack_dir / "K01-helm.glb", axis_mode=axis_mode)

    baseline_inputs = {
        f"{target}/K01-helm.glb": sha256_file(pack_dir / "K01-helm.glb"),
        f"{target}/spec.json": sha256_file(pack_dir / "spec.json"),
        "utensil-M02R2-H06R3-C02/geometry.json": sha256_file(utensil_path),
    }

    retire_audit = audit_retire_list(list(spec.get("retire", [])), set(glb_meshes.keys()))

    # Resolve the 4 target modules (with explicit H06R3 baseline fallback where H07 modules are not yet present)
    m_cookware = find_glb_module(glb_meshes, EXPECTED_MODULE_PREFIXES["cookware"])
    m_mixer = find_glb_module(glb_meshes, EXPECTED_MODULE_PREFIXES["mixer"])
    m_roll_mat = find_glb_module(glb_meshes, EXPECTED_MODULE_PREFIXES["basin_roll_mat"])
    m_dry_dock = find_glb_module(glb_meshes, EXPECTED_MODULE_PREFIXES["galley_dry_dock"])
    m_scullery = find_glb_module(glb_meshes, EXPECTED_MODULE_PREFIXES["scullery"])

    data_gaps = []
    if m_cookware is None:
        m_cookware = utensil_meshes["part_00179"]
        cookware_source = "H06R3_baseline_fallback (part_00179 + part_01343)"
        data_gaps.append("Cookware GLB module not present in target pack; evaluated baseline pot part_00179 + lid part_01343.")
    else:
        cookware_source = f"{target}_glb ({m_cookware['id']})"

    if m_mixer is None:
        m_mixer = utensil_meshes["part_01332"]
        mixer_source = "H06R3_baseline_fallback (part_01332)"
        data_gaps.append("Mixer GLB module not present in target pack; evaluated baseline faucet part_01332.")
    else:
        mixer_source = f"{target}_glb ({m_mixer['id']})"

    assert m_roll_mat is not None and m_dry_dock is not None and m_scullery is not None, "Missing core galley modules in GLB"

    # Check 2: Cookware vs Cooktop burner ring center
    cooktop = utensil_meshes["part_00178"]
    rings = extract_burner_rings(cooktop)
    large_ring = rings[0]
    # Measure pot body center (for baseline part_00179, lid part_01343 gives exact circular body center; for GLB Cookware use lower cylindrical body Z<118 & X<-118)
    if m_cookware["id"] == "part_00179":
        lid = utensil_meshes["part_01343"]
        lxs, lys = [p[0] for p in lid["verts"]], [p[1] for p in lid["verts"]]
        pot_center = [(min(lxs) + max(lxs)) / 2.0, (min(lys) + max(lys)) / 2.0]
        pot_dia = [max(lxs) - min(lxs), max(lys) - min(lys)]
    else:
        body_v = [p for p in m_cookware["verts"] if p[2] <= m_cookware["boundsCm"][0][2] + 3.0]
        bxs, bys = [p[0] for p in body_v], [p[1] for p in body_v]
        pot_center = [(min(bxs) + max(bxs)) / 2.0, (min(bys) + max(bys)) / 2.0]
        pot_dia = [max(bxs) - min(bxs), max(bys) - min(bys)]

    center_offset_cm = math.hypot(
        pot_center[0] - large_ring["centerXYCm"][0],
        pot_center[1] - large_ring["centerXYCm"][1],
    )
    pot_vs_cooktop = evaluate_pair(
        m_cookware,
        cooktop,
        region=([-148.0, -251.0, 108.0], [-86.0, -193.0, 125.0]),
        expect_contact=True,
        contact_tol_cm=0.06,
        max_gap_cm=0.20,
    )
    cookware_check = {
        "source": cookware_source,
        "burnerRingsDetected": rings,
        "targetLargeBurnerXYCm": large_ring["centerXYCm"],
        "potBodyCenterXYCm": [round(pot_center[0], 2), round(pot_center[1], 2)],
        "potBodyDiameterCm": [round(pot_dia[0], 2), round(pot_dia[1], 2)],
        "xyCenterOffsetCm": round(center_offset_cm, 3),
        "seatingContact": pot_vs_cooktop,
        "centeredOk": center_offset_cm <= 1.0,
    }

    # Check 3: Mixer / Faucet spout vertical drop line vs Sink Basin & Roll Mat
    tip_x, tip_y, tip_z = extract_spout_tip(m_mixer)
    hit_roll_mat_z = vertical_down_ray_hit_z(tip_x, tip_y, tip_z, m_roll_mat)
    hit_basin_z = vertical_down_ray_hit_z(tip_x, tip_y, tip_z, m_scullery)
    # Basin inner opening from countertop cutout: X in [-49.0, -2.5], Y in [-279.5, -216.7]
    basin_open_x = (-49.0, -2.5)
    basin_open_y = (-279.5, -216.7)
    inside_basin_xy = (basin_open_x[0] < tip_x < basin_open_x[1]) and (basin_open_y[0] < tip_y < basin_open_y[1])
    lands_in_basin_floor = inside_basin_xy and (hit_basin_z is not None and hit_basin_z < 105.0)
    rm_b = m_roll_mat["boundsCm"]
    # Horizontal clearance from spout drop (tip_x, tip_y) to roll mat XY AABB
    rm_dx = max(rm_b[0][0] - tip_x, 0.0, tip_x - rm_b[1][0])
    rm_dy = max(rm_b[0][1] - tip_y, 0.0, tip_y - rm_b[1][1])
    horiz_margin_to_roll_mat_cm = round(math.hypot(rm_dx, rm_dy), 3)
    mixer_check = {
        "source": mixer_source,
        "spoutTipCm": [tip_x, tip_y, tip_z],
        "verticalDropHitsRollMat": hit_roll_mat_z is not None,
        "rollMatHitZCm": hit_roll_mat_z,
        "basinFloorHitZCm": hit_basin_z,
        "insideBasinOpeningXY": inside_basin_xy,
        "landsInBasinFloor": lands_in_basin_floor,
        "horizontalMarginToRollMatCm": horiz_margin_to_roll_mat_cm,
        "passed": lands_in_basin_floor and (hit_roll_mat_z is None),
    }

    # Check 4: Roll Mat two-foot support (aft foot X < -47.0, fore foot X > -2.0) on SM_Scullery ledge
    aft_foot_support = evaluate_pair(
        m_roll_mat,
        m_scullery,
        region=([-52.0, -248.0, 107.0], [-47.0, -229.0, 112.0]),
        expect_contact=True,
        contact_tol_cm=0.10,
        max_gap_cm=0.25,
    )
    fore_foot_support = evaluate_pair(
        m_roll_mat,
        m_scullery,
        region=([-2.0, -248.0, 107.0], [3.0, -229.0, 112.0]),
        expect_contact=True,
        contact_tol_cm=0.10,
        max_gap_cm=0.25,
    )
    # Bearing width on countertop cutout ledges (cutout X=[-49.0, -2.5])
    aft_bearing_cm = round(max(0.0, -49.0 - m_roll_mat["boundsCm"][0][0]), 2)
    fore_bearing_cm = round(max(0.0, m_roll_mat["boundsCm"][1][0] - (-2.5)), 2)
    roll_mat_support_check = {
        "rollMatBoundsCm": [[round(c, 2) for c in m_roll_mat["boundsCm"][0]], [round(c, 2) for c in m_roll_mat["boundsCm"][1]]],
        "aftFootBearingWidthOnLedgeCm": aft_bearing_cm,
        "foreFootBearingWidthOnLedgeCm": fore_bearing_cm,
        "aftFootVsScullery": aft_foot_support,
        "foreFootVsScullery": fore_foot_support,
        "bothFeetSupportedOk": (
            aft_foot_support["classification"] in ("normal_mounting_contact", "tight_seam_gap")
            and fore_foot_support["classification"] in ("normal_mounting_contact", "tight_seam_gap")
            and aft_bearing_cm >= 1.0
            and fore_bearing_cm >= 1.0
        ),
    }

    # Check 5: Canister rack / Galley dry dock (and original rack part_01348) vs Pot & Pot Handle
    handle_region = ([-122.0, -242.0, 108.0], [-95.0, -210.0, 128.0])
    dry_dock_vs_pot_full = evaluate_pair(
        m_dry_dock,
        m_cookware,
        region=([-145.0, -300.0, 108.0], [-52.0, -198.0, 140.0]),
        expect_contact=False,
        contact_tol_cm=0.05,
    )
    dry_dock_vs_handle = evaluate_pair(
        m_dry_dock,
        m_cookware,
        region=handle_region,
        expect_contact=False,
        contact_tol_cm=0.05,
    )
    rack_1348_vs_pot = evaluate_pair(
        utensil_meshes["part_01348"],
        m_cookware,
        region=([-145.0, -309.0, 108.0], [-85.0, -210.0, 155.0]),
        expect_contact=False,
        contact_tol_cm=0.05,
    )
    canister_rack_check = {
        "dryDockModule": m_dry_dock["id"],
        "origCanisterRackPart": "part_01348",
        "cookwareSource": cookware_source,
        "fullPotVsDryDock": dry_dock_vs_pot_full,
        "handleZoneVsDryDock": dry_dock_vs_handle,
        "potAndHandleVsOrigCanisterRack_part_01348": rack_1348_vs_pot,
        "clearOfInterpenetration": (
            dry_dock_vs_pot_full["crossingTriPairs"] == 0
            and dry_dock_vs_handle["crossingTriPairs"] == 0
            and rack_1348_vs_pot["crossingTriPairs"] == 0
        ),
    }

    all_passed = (
        retire_audit["passed"]
        and cookware_check["centeredOk"]
        and mixer_check["passed"]
        and roll_mat_support_check["bothFeetSupportedOk"]
        and canister_rack_check["clearOfInterpenetration"]
    )

    return {
        "schema": "k01-galley-fit-h07/1",
        "ticket": "ZG-K01-GALLEY-FIT-H07",
        "targetPack": target,
        "axisMode": axis_mode,
        "coordinateConvention": "+X fore, +Y starboard, +Z up (UE ship-local cm)",
        "baselineInputs": baseline_inputs,
        "dataGaps": data_gaps,
        "allChecksPassed": all_passed,
        "checks": {
            "retireListAudit": retire_audit,
            "cookwareVsBurnerCenter": cookware_check,
            "mixerSpoutVerticalDrop": mixer_check,
            "rollMatTwoFootSupport": roll_mat_support_check,
            "canisterRackToPotHandle": canister_rack_check,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline triangle-mesh galley fit validator for H06R3 / H07 / H07R2.")
    ap.add_argument("--workspace-root", default=".", help="Workspace root containing Starship-Unreal-Lab")
    ap.add_argument("--target", default="H06R3", help="Pack name under K01Interior1032 (e.g. H06R3, H07, H07R2)")
    ap.add_argument("--pack-dir", default="", help="Optional explicit path to a pack directory containing K01-helm.glb and spec.json")
    ap.add_argument("--out", default="", help="Optional path to write JSON results")
    args = ap.parse_args()

    pack_override = Path(args.pack_dir) if args.pack_dir else None
    try:
        res = validate_galley_h07(Path(args.workspace_root), target=args.target, pack_dir_override=pack_override)
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    text = json.dumps(res, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
    else:
        print(text)
    return 0 if res["allChecksPassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
