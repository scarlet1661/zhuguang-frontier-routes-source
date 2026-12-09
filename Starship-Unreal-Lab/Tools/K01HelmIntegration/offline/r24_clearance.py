"""R24 differential fit audit. Run with host Python. Default: final native-r24 GLB.

--stage r23 or r24-source: preflight the reopened candidate's evaluated changes,
in the R22 GLB + retained hull. These two modes cannot certify an export.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter
from functools import cached_property
from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVID = ROOT / "Automation/Evidence"
HELM = EVID / "K01HelmIntegration"
OLD = HELM / "native-r22"
NEW = HELM / "native-r24"
R23 = EVID / "K01HelmOffline/R23/final"
OUT = EVID / "K01HelmOffline/R24"
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.2/blender.exe")
EPS = .0001  # cm, independent narrow-phase clipping tolerance


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Part:
    def __init__(self, tris, module, parent=None):
        self.t = np.asarray(tris, dtype="f4")
        self.module = module
        self.parent = parent
        self.box = fit.bounds(self.t)

    @cached_property
    def tree(self):
        return fit.tree(self.t)

    @cached_property
    def closed(self):
        # GLB seams duplicate vertices; weld only identical exported positions.
        _, index = np.unique(self.t.reshape(-1, 3), axis=0, return_inverse=True)
        f = index.reshape(-1, 3)
        edges = np.sort(np.stack([f, np.roll(f,1,axis=1)], axis=2).reshape(-1,2),axis=1)
        _, count = np.unique(edges[edges[:,0] != edges[:,1]], axis=0, return_counts=True)
        return len(count) > 0 and bool(np.all(count == 2))


def contained_vertex(inner, solid):
    if (inner.box[0] < solid.box[0]-EPS).any() or (inner.box[1] > solid.box[1]+EPS).any():
        return None
    if not solid.closed:
        return None
    # With disjoint boundaries a positive witness is sufficient to prove burial.
    # Probe extra islands for disconnected objects; don't infer that the entire
    # fitting is inside from a positive result on one island.
    for i in np.linspace(0, len(inner.t)-1, min(5,len(inner.t)), dtype=int):
        p = inner.t[i].mean(0)
        _, _, _, nearest = solid.tree.find_nearest(p)
        if nearest is None or nearest < .001:
            continue
        inside = True
        for ray in ((.311,.735,.602),(-.835,.498,-.234),(.476,-.227,.850)):
            direction = np.array(ray)
            direction /= np.linalg.norm(direction)
            start, crossings = p, 0
            while True:
                hit, _, ix, _ = solid.tree.ray_cast(start, direction)
                if ix is None:
                    break
                crossings += 1
                start = np.array(hit) + direction*.0005
            if crossings % 2 == 0:
                inside = False
                break
        if inside:
            return {"witnessCm":p.round(4).tolist(), "depthToSurfaceCm":round(nearest,4)}
    return None


def deck(folder):
    fit.NATIVE = folder
    parts = {}
    for row, t in fit.candidate_triangles():
        name = row["object"]
        if name in parts or len(t) != row["triangles"]:
            raise ValueError(("GLB object range", name))
        parts[name] = Part(t, row["module"], row["sourceParent"])
    return parts


def evaluated(obj, graph):
    ev = obj.evaluated_get(graph)
    mesh = ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        xyz = np.empty(len(mesh.vertices)*3, dtype="f4")
        mesh.vertices.foreach_get("co", xyz)
        ix = np.empty(len(mesh.loop_triangles)*3, dtype="i4")
        mesh.loop_triangles.foreach_get("vertices", ix)
        mat = np.asarray(ev.matrix_world, dtype="f4")
        pos = (xyz.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3]) * [1, -1, 1]
        return pos[ix.reshape(-1, 3)]
    finally:
        ev.to_mesh_clear()


def scene_changes(old, manifest, native):
    expected = {n:p.module for n, p in old.items()}
    candidate = dict(old) if native is None else native
    graph = bpy.context.evaluated_depsgraph_get()
    names = set()
    for row in manifest["changes"]:
        n, mod, action = (row[k] for k in ("object", "module", "action"))
        if n in names or action not in {"add", "remove", "edit"}:
            raise ValueError(("Invalid manifest", n, action))
        names.add(n)
        if (action == "add") != (n not in expected) or expected.get(n, mod) != mod:
            raise ValueError(("Invalid R22 ownership", n, mod))
        if action == "remove":
            del expected[n]
            if native is None:
                del candidate[n]
            continue
        expected[n] = mod
        if native is None:
            obj = bpy.context.scene.objects[n]
            if obj.hide_render or all(c.hide_render for c in obj.users_collection):
                raise ValueError(("Hidden declared fitting", n))
            candidate[n] = Part(evaluated(obj, graph), mod, obj.parent.name if obj.parent else None)
    if {n:p.module for n, p in candidate.items()} != expected:
        raise ValueError("Assembled export differs from installation manifest")
    edits, undeclared = set(), []
    for n, p in candidate.items():
        same = n in old and np.array_equal(p.t, old[n].t)
        if not same:
            edits.add(n)
            if n not in names:
                undeclared.append(n)
        elif native is not None:
            candidate[n] = old[n]
    return candidate, edits, undeclared


def contacts(a, b, volumes=False):
    """Retain real cut witnesses; BVH uses only emitted triangles. Never accept just an AABB hit."""
    pairs = a.tree.overlap(b.tree)
    if not pairs:
        if volumes:
            for key, inner, outer in (("firstInsideSecond",a,b),("secondInsideFirst",b,a)):
                hit = contained_vertex(inner, outer)
                if hit:
                    return {"containedWitness":key,**hit}
        return None
    # Stratify witnesses across the BVH result. If none confirm, test EVERY
    # remaining pair before deciding there is no physical surface contact.
    first = np.linspace(0, len(pairs)-1, min(12, len(pairs)), dtype=int)
    pts, witnesses = [], []
    for k in first:
        i, j = pairs[k]
        segment = fit.intersection(a.t[i].astype(float), b.t[j].astype(float))
        if segment:
            pts.extend(segment)
            witnesses.append(np.mean(segment,axis=0))
    if not pts:
        for i, j in pairs:
            pts = fit.intersection(a.t[i].astype(float), b.t[j].astype(float))
            if pts:
                witnesses.append(np.mean(pts,axis=0))
                break
    if not pts:
        return None
    result = {"bvhTrianglePairs":len(pairs), "witnessCm":np.round(pts[0], 4).tolist(),
              "sampledCutsBoundsCm":fit.bounds(np.array(pts)).round(4).tolist()}
    if volumes:
        result["cutWitnessesCm"] = np.round(witnesses,4).tolist()
        # Stable across GLB primitive regrouping. Identical touching triangle
        # sets distinguish an inherited joint from a new cut in the same pair.
        ix = np.array(pairs)
        fingerprints = []
        for part, ids in ((a,ix[:,0]),(b,ix[:,1])):
            corners = np.ascontiguousarray(np.rint(part.t[np.unique(ids)]*1000).astype("<i4"))
            vertices = corners.view("V12").reshape(-1,3)
            faces = np.ascontiguousarray(np.sort(vertices,axis=1)).view("V36").ravel()
            fingerprints.append(hashlib.sha256(np.sort(faces).tobytes()).hexdigest())
        result["touchingFacesAtMicronSHA256"] = sorted(fingerprints)
    return result


def overlaps(part, boxes):
    return np.flatnonzero(((boxes[:, 1] >= part.box[0]-EPS) &
                           (boxes[:, 0] <= part.box[1]+EPS)).all(axis=1))


def static_contacts(parts, focus):
    names = sorted(parts)
    boxes = np.array([parts[n].box for n in names])
    records = {}
    for n in sorted(focus & parts.keys()):
        for i in overlaps(parts[n], boxes):
            other = names[i]
            if n == other or (other in focus and other < n):
                continue
            cut = contacts(parts[n], parts[other], volumes=True)
            if cut:
                if "containedWitness" in cut:
                    cut["insidePart"] = n if cut.pop("containedWitness") == "firstInsideSecond" else other
                records[tuple(sorted((n, other)))] = cut
    return records


def door_contact(tris, moving, shift):
    """Separating axes of a triangle and the convex prism swept by one moving triangle."""
    end = moving + shift
    lo = np.minimum(moving.min(1), end.min(1))
    hi = np.maximum(moving.max(1), end.max(1))
    tlo, thi = tris.min(1), tris.max(1)
    for j, face in enumerate(tris):
        for k in np.flatnonzero(((hi >= tlo[j]-EPS) & (lo <= thi[j]+EPS)).all(1)):
            base = moving[k]
            prism = np.vstack([base, end[k]])
            u, v = np.roll(face, 1, axis=0)-face, np.roll(base, 1, axis=0)-base
            prism_edges = np.vstack([v, shift])
            fn, pn = np.cross(u[0], u[1]), np.cross(v[0], v[1])
            axes = np.vstack([fn, pn, np.cross(v, shift),
                              np.cross(u[:, None, :], prism_edges).reshape(-1, 3),
                              np.cross(fn, u), np.cross(pn, prism_edges)])
            norms = np.linalg.norm(axes, axis=1)
            valid = norms > 1e-9
            axes = (axes[valid] / norms[valid, None]).T
            a, b = face @ axes, prism @ axes
            if not np.any((a.min(0) > b.max(0)+EPS) | (b.min(0) > a.max(0)+EPS)):
                return {"fixedTriangle":j, "movingTriangle":int(k)}
    return None


def doors_and_entry(deck_parts, hull):
    report = {}
    opened = dict(hull)
    binding = read(ROOT / "SourceData/runtime-bindings.json")
    door = next(d for d in binding["motion"]["doors"] if d["id"] == "n01100")
    if door["panels"] != ["n01101","n01107"] or door["halfWidth"] != .9:
        raise ValueError("Pressure door motion changed")
    for side, names in fit.DOORS.items():
        sign = -1 if side == "negative" else 1
        shift = np.array([0., 95.*sign, 0.])
        for leaf in names:
            opened[leaf] = Part(hull[leaf].t + [0, 140*sign, 0], hull[leaf].module)
            moving = hull[leaf].t + [0, 45*sign, 0]
            box = fit.bounds(np.concatenate([moving, moving+shift]))
            gaps = {n:fit.box_distance(box, p.box) for n, p in deck_parts.items()}
            hits = {}
            for n, gap in gaps.items():
                if gap <= EPS:
                    cut = door_contact(deck_parts[n].t, moving, shift)
                    if cut:
                        hits[n] = cut
            report[leaf] = {"sweptBoundsLowerBoundCm":round(min(gaps.values()), 4),
                            "nearestByBounds":min(gaps, key=gaps.get), "sweptTriangleHits":hits}
    walk = read(HELM / "fit/entry-clearance.json")
    feet = np.array(walk["approach"])
    r, h = (walk["realCapsule"][k] for k in ("radius", "halfHeight"))
    x0, y, z = feet[0]
    x1, y1, z1 = feet[1]
    if (y, z) != (y1, z1):
        raise ValueError("Entry proof requires level straight route")
    routebox = np.array([[x0-r, y-r, z],[x1+r, y+r, z+h*2]])
    intrude = {}
    prism = np.array([[399,-89.99,4.26],[460,89.99,242.]])
    opening = []
    for n, p in (deck_parts | opened).items():
        if measure.crosses_prism(p.t, p.box, prism):
            opening.append(n)
        if fit.box_distance(p.box, routebox) > EPS:
            continue
        t = p.t[p.t[:, :, 2].max(1) > z+EPS]
        if not len(t):
            continue
        obj = Part(t, p.module)
        # At most sqrt(2) cm from every point of the continuous swept capsule axis.
        # Tighten the lattice only on the intersecting projected object span.
        xs = np.linspace(x0, x1, math.ceil((x1-x0)/2)+1)
        zs = np.linspace(z+r, z+h*2-r, math.ceil((2*h-2*r)/2)+1)
        near_x = xs[(xs >= obj.box[0,0]-r-2) & (xs <= obj.box[1,0]+r+2)]
        near_z = zs[(zs >= obj.box[0,2]-r-2) & (zs <= obj.box[1,2]+r+2)]
        distance = math.inf
        for xx in near_x:
            for zz in near_z:
                hit, _, _, d = obj.tree.find_nearest((xx, y, zz))
                if hit is not None and d < distance:
                    distance, witness = d, list(hit)
        if distance <= r+math.sqrt(2):
            intrude[n] = {"sampleGapCm":round(distance-r, 4), "surfaceCm":witness,
                          "status":"intersects" if distance < r-EPS else "unresolved within lattice bound"}
    return {"pressureDoor":report, "openAperturePrismIntruders":sorted(opening),
            "openApproach":{"feetEndpointsCm":feet.tolist(), "radiusCm":r, "halfHeightCm":h,
                            "candidateOrRetainedHits":intrude}}


def throttle(parts, changed):
    from detail_measure import deck
    origin, axes = deck(-1)
    mirror = np.array([1.,-1.,1.])
    pivot = (origin + [20.,8.4,110.75] @ axes) * mirror
    axis = axes[0]*mirror
    # Axial vector changes sign under Blender -> UE reflection.
    axis = -axis
    moving = {n:p for n,p in parts.items() if p.parent == "throttle"}
    fixed = {n:p for n,p in parts.items() if n not in moving}
    if len(moving) < 12 or not any("grip" in n.lower() or "broad palm" in n for n in moving):
        raise ValueError("Incomplete throttle group")
    names = sorted(fixed)
    boxes = np.array([fixed[n].box for n in names])
    hits = {}
    uncertified = set()
    for n, p in moving.items():
        t = p.t.astype(float)-pivot
        radial = np.linalg.norm(np.cross(t,axis),axis=2).max()
        # Half the angle spacing from any pose to a sampled pose.
        pad = 2*radial*math.sin(math.radians(.5)/2)
        for degrees in range(-12, 13):
            angle = math.radians(degrees)
            transformed = (t*math.cos(angle) + np.cross(axis, t)*math.sin(angle)
                           + np.outer(t.reshape(-1,3) @ axis, axis).reshape(t.shape)*(1-math.cos(angle)))
            pose = Part(transformed+pivot, p.module)
            for i in overlaps(pose, boxes + np.array([[-pad],[pad]])):
                other = names[i]
                if n not in changed and other not in changed:
                    continue
                key = (n, other)
                fp = fixed[other]
                if fit.box_distance(pose.box,fp.box) <= pad:
                    lo, hi = fp.t.min(1), fp.t.max(1)
                    lower = np.maximum(np.maximum(lo-pose.box[1], pose.box[0]-hi),0)
                    local = fp.t[np.linalg.norm(lower,axis=1) <= pad+EPS]
                    if len(local):
                        moving_lo, moving_hi = pose.t.min(1), pose.t.max(1)
                        for tri in local:
                            gap = np.maximum(np.maximum(tri.min(0)-moving_hi, moving_lo-tri.max(0)),0)
                            if np.linalg.norm(gap,axis=1).min() <= pad+EPS:
                                uncertified.add(key)
                                break
                if fit.box_distance(pose.box,fp.box) > EPS:
                    continue
                if key in hits:
                    if pose.tree.overlap(fixed[other].tree):
                        hits[key]["additionalBVHPosesDeg"].append(degrees)
                    continue
                cut = contacts(pose, fixed[other])
                if cut:
                    hits[key] = {"confirmedPoseDeg":degrees, "cut":cut, "additionalBVHPosesDeg":[]}
    return {"pivotCm":pivot.round(5).tolist(), "axis":axis.tolist(),
            "stepDeg":1, "designRangeDeg":[-12,12], "moving":sorted(moving),
            "continuousBoundUnresolvedAcrossSamples":sorted(uncertified),
            "contacts":[{"moving":a,"fixed":b,**r} for (a,b),r in hits.items()]}


def other_controls(parts, changed):
    # The grip's nominal rotation stops aren't specified. Bound ANY rotation
    # around ANY point in its actual gimbal block; report the supported cone,
    # not a made-up normal input angle. The boot and stem mate with the grip.
    grip = parts["stick"]
    mount = parts["Sidestick | gimbal mounting block"]
    lo, hi = grip.t.min(1), grip.t.max(1)
    largest = np.maximum(np.abs(lo-mount.box[1]), np.abs(hi-mount.box[0]))
    radius = np.linalg.norm(largest,axis=1)
    minimum, nearest = 180., None
    for name, p in parts.items():
        if name in ("stick","Sidestick | short socketed control shaft"):
            continue
        dist = fit.box_distance(grip.box,p.box)
        if dist >= 2*radius.max()*math.sin(math.radians(minimum)/2):
            continue
        # Lower bound each static triangle against the grip AABB. Only refine
        # triangles capable of changing the current limiting angle.
        slo, shi = p.t.min(1),p.t.max(1)
        near = np.maximum(np.maximum(slo-grip.box[1],grip.box[0]-shi),0)
        possible = np.flatnonzero(np.linalg.norm(near,axis=1) <
                                  2*radius.max()*math.sin(math.radians(minimum)/2))
        for i in possible:
            gap = np.maximum(np.maximum(slo[i]-hi, lo-shi[i]),0)
            ratio = np.min(np.linalg.norm(gap,axis=1)/(2*radius))
            angle = math.degrees(2*math.asin(min(1.,ratio)))
            if angle < minimum:
                minimum, nearest = angle,name
    # Two independent geometrical pivots per side. Regardless of yaw/toe
    # angles, a vertex stays inside a cylinder coaxial to the real Y shaft.
    # This tests new surrounding obstacles, not the existing link/rod joints.
    pedals = {}
    shoe = {}
    for side in (-1,1):
        arm = f"K01 pedals | yaw lever {side}"
        toe = f"K01 pedals | toe lever {side}"
        moving = {n:p for n,p in parts.items() if p.parent in (arm,toe)}
        if len(moving) < 25:
            raise ValueError(("Missing articulated pedal assembly",side,len(moving)))
        top, low = np.array([860.45,72.30]), np.array([823.,53.70])
        possible = set()
        for n, p in moving.items():
            reach = np.linalg.norm(p.t[:,:,[0,2]]-(low if p.parent==toe else top),axis=2).max()
            if p.parent == toe:
                reach += np.linalg.norm(low-top)
            for other in changed & parts.keys() - moving.keys():
                q = parts[other]
                if q.box[0,1] > p.box[1,1] or p.box[0,1] > q.box[1,1]:
                    continue
                loq, hiq = q.t.min(1),q.t.max(1)
                gap = np.maximum(np.maximum(loq[:,[0,2]]-top,top-hiq[:,[0,2]]),0)
                mask = (loq[:,1] <= p.box[1,1]) & (hiq[:,1] >= p.box[0,1])
                if np.any((np.linalg.norm(gap,axis=1)<=reach) & mask):
                    possible.add(other)
        pedals[str(side)] = {"movingObjects":len(moving), "fullTurnBoundUnresolved":sorted(possible),
                             "changedArticulatedParts":sorted(moving.keys() & changed)}
        # Same heel/toe working envelope as the approved R22 installation fit.
        suffix = "" if side < 0 else ".001"
        rim = parts["Heel trough | pressed stainless perimeter"+suffix]
        box = np.array([rim.box[0],rim.box[1]+[0,0,30.]])
        shoe[str(side)] = sorted(n for n in changed & parts.keys()
                                 if measure.crosses_prism(parts[n].t,parts[n].box,box))
    return {"stickGrip":{"socketMate":"Sidestick | short socketed control shaft",
                         "mountBoundsCm":mount.box.tolist(),"limitingObject":nearest,
                         "guaranteedClearBelowAngleDeg":math.floor(minimum*1000)/1000,
                         "scope":"Fitted grip versus neighbours; arbitrary-axis rotation with centre inside gimbal casting. No stops or boot deformation specified."},
            "pedalEnvelopes":pedals,"heelAndShoe":{"extraHeightCm":30,"contacts":shoe}}


def pedal_motion(old, cur, hull, changed):
    ref_path = EVID/"K01HelmClayOptions/k01-line-cockpit/pedals/fit.json"
    spec = read(ref_path)
    result = {"designSource":str(ref_path.relative_to(ROOT)), "notGameplayBound":spec["notGameplayBound"],
              "upperArmDegrees":spec["upperArmExcursionDegrees"],"toeDegrees":spec["toeDegrees"],
              "posesPerSide":0,"changedPartsContactRecords":[]}
    graph = bpy.context.evaluated_depsgraph_get()
    reflect = np.diag([1.,-1.,1.,1.])
    for side in (-1,1):
        arm,toe = (bpy.context.scene.objects[f"K01 pedals | {k} lever {side}"] for k in ("yaw","toe"))
        if toe.parent != arm or any(abs(o.rotation_euler.y) > 1e-6 for o in (arm,toe)):
            raise ValueError("Not original neutral pedal linkage")
        for pivot, expected in ((arm,spec["nativeUpperXZ"]),(toe,spec["nativeLowerPinXZ"])):
            if not np.allclose(np.array(pivot.matrix_world.translation)[[0,2]],expected,atol=.002):
                raise ValueError(("Edited pedal pivot",pivot.name))
        moving = {n for n,p in (old|cur).items() if p.parent in (arm.name,toe.name)}
        if not all(n in bpy.data.objects for n in moving):
            raise ValueError("Moving object removed from source; explicit R22 pivot comparison required")
        neutral = {n:np.linalg.inv(np.array(bpy.data.objects[n].evaluated_get(graph).matrix_world)) for n in moving}
        before = dict(old | hull)
        after = dict(cur | hull)
        poses = 0
        summary = {}
        try:
            for yaw in range(spec["upperArmExcursionDegrees"][0],spec["upperArmExcursionDegrees"][1]+1):
                arm.rotation_euler.y = math.radians(yaw)
                for pitch in spec["toeDegrees"]:
                    toe.rotation_euler.y = math.radians(pitch)
                    bpy.context.view_layer.update()
                    poses += 1
                    for n in moving:
                        m = reflect @ np.asarray(bpy.data.objects[n].evaluated_get(graph).matrix_world) @ neutral[n] @ reflect
                        for test,base in ((before,old),(after,cur)):
                            if n in base:
                                p = base[n]
                                test[n] = Part(p.t @ m[:3,:3].T + m[:3,3],p.module,p.parent)
                    for version, scene in (("R22",before),("candidate",after)):
                        # Same toe-carrier fixings are rigid mates at all poses.
                        # Test the moving carrier against different-parent parts
                        # and every surrounding fitting; include both sides if changed.
                        focus = moving & scene.keys()
                        names = sorted(scene)
                        boxes = np.array([scene[n].box for n in names])
                        for n in focus:
                            p = scene[n]
                            for i in overlaps(p,boxes):
                                other = names[i]
                                if not ({n,other} & changed) or (other in focus and other <= n):
                                    continue
                                if other in focus and p.parent == scene[other].parent:
                                    continue
                                key = (version,n,other)
                                if key in summary and p.tree.overlap(scene[other].tree):
                                    summary[key]["poses"].append([yaw,pitch])
                                    continue
                                cut = contacts(p,scene[other])
                                if cut:
                                    summary[key] = {"poses":[[yaw,pitch]], "firstConfirmedCut":cut}
        finally:
            for o in (toe,arm):
                o.rotation_euler.y = 0.
            bpy.context.view_layer.update()
        result["posesPerSide"] = poses
        result["changedPartsContactRecords"].extend(
            {"side":side,"version":v,"moving":a,"other":b,**rec} for (v,a,b),rec in sorted(summary.items()))
    return result


def ray_hits(parts, focus, eye, points):
    transparent = {"mfd-1-systems","mfd-2-nav","K01 flight | anti-reflective protective window",
                   "K01 berth | anti-reflective protective window",*fit.WINDSCREENS}
    rays = points-eye
    lengths = np.linalg.norm(rays, axis=1)
    dirs = rays/lengths[:, None]
    inverse = 1/np.where(abs(dirs)>1e-14,dirs,1e-14)
    dist = lengths.copy()
    first = np.full(len(points), "", dtype=object)
    for n in focus:
        if n in transparent:
            continue
        p = parts[n]
        a,b = (p.box[:,None,:]-eye)*inverse
        near = np.maximum(np.minimum(a,b).max(1), 0)
        far = np.minimum(np.maximum(a,b).min(1), dist)
        for i in np.flatnonzero(near <= far):
            _,_,ix,d = p.tree.ray_cast(eye, dirs[i], dist[i]-.001)
            if ix is not None:
                dist[i], first[i] = d, n
    return first


def eyes(parts, changed, fitref):
    focus = changed & parts.keys()
    # Use named surfaces from the source receipt, not an axis-aligned opening.
    targets = {}
    for name, row in fitref["screens"].items():
        a,b,_,d = np.array(row["lcdCornersUV00_10_11_01"])
        targets["LCD "+name] = np.array([a+(b-a)*u+(d-a)*v
            for u in np.linspace(.005,.995,81) for v in np.linspace(.005,.995,41)])
    for name, row in fitref["windows"].items():
        # Interior barycentric samples on the actual source triangles.
        t = parts[row["part"]].t
        targets["glass "+name] = np.concatenate([a+(b-a)*u+(c-a)*v
            for u in np.linspace(.01,.98,15) for v in np.linspace(.01,.99-u,15)
            for a,b,c in [t.transpose(1,0,2)]])
    groups = []
    for key, points in targets.items():
        for delta in ([0,0,0],[10,0,6],[0,8,0],[0,-8,0]):
            eye = np.array(fitref["eye"]["point"]) + delta
            groups.append((key,delta,ray_hits(parts,focus,eye,points),eye,points))
    return groups


def classification(a, b, old, current):
    if current is None:
        return "removed"
    for x,y in ((a,b),(b,a)):
        if y in fit.WINDSCREENS or y.startswith(("Optics | recessed active matrix","K01 flight | LCD","K01 berth | LCD")):
            return "protected-surface"
        if x.startswith("R24 windscreen |"):
            return "interior-frame-landing-review" if y=="part_01838" else "unexpected-windscreen-neighbour"
        if "formed plenum apron" in x:
            if y.startswith("Instrument joint |") and any(s in y for s in (
                    "splayed demister support","turned pickup for demister lip",
                    "upper flange captive head","upper flange isolating cup")):
                return "plenum-fastener-bay-interference"
            if y.startswith(("R8 | port formed service saddle", "R8 | starboard formed service saddle",
                             "Instrument joint | removable demist shelf")):
                return "designed-shelf-or-saddle-landing"
        if x.startswith("R23 instrument | directional demist lip") and y.startswith("R7 demist | rolled outlet flange"):
            if x.split()[-1] == y.split()[-1]:
                return "formed-lip-on-original-flange"
        if "keyed mounting shoe" in x and "instrument cluster curved end casting" in y:
            return "shoe-seated-in-cheek"
        if "forged pull with keyed overmould" in x and "keyed mounting shoe" in y:
            return "extractor-root-in-shoe"
        if x == "R23 | moulded finger shoe under lift lip" and y == "Head | dished moulded rear carrier and returned lip":
            return "headrest-finger-insert-landing"
        if x.startswith("R23 | Port throttle") and y.startswith(("R23 | Port throttle", "Throttle | clamped grip saddle")):
            return "throttle-sleeve-or-clamp-landing"
        if x in ("R23 instrument | berth transition cap","R23 instrument | port cheek cap","R23 instrument | removable glare hood") and y == "Binnacle | flight top casting":
            return "visor-foot-on-casting"
        if x == "stick" and y == "Sidestick | short socketed control shaft":
            return "grip-to-shaft-landing"
        if x.startswith("R24 Deck |"):
            if "lift-out non-slip" in x and "rolled tray" in y:
                return "tread-in-original-pocket-of-rolled-tray"
            if "rolled tray" in x and y in {"part_00729","part_00730","part_00732","part_00733"}:
                return "tray-bottom-on-original-deck"
        if x.startswith("R24 Pedal | bed retainer") and y.startswith((
                "K01 pedals | moulded sole tread","K01 pedals | flanged footplate and rubber seat")):
            return "captured-fastener-through-rubber-into-pedal"
        if x=="R24 Seat | recessed lower kick rubber" and y=="Back | pressed access pan between hinge rails":
            return "sacrificial-kick-insert-seated-on-pressed-pan"
        if x.startswith("R24 Seat | captured elbow insert") and y.startswith("Seat works | moulded forearm pad"):
            return "elbow-insert-seated-in-recess"
        if x.startswith("R24 |") and "wall ledge heel saddles" in x and (
            y.startswith("Hull lining | CockpitWallReturn") or y in {"Starboard | inner liner and returns to the retained outer facing","Sidewall | pierced continuous inner web.001"}):
            return "saddle-lands-on-web-and-cabinet"
        if x.startswith("R24 |") and "roof liner " in x and y in {
            "part_02276","part_02277","part_02278","part_02279","part_02280","part_02281"}:
            return "roof-pressing-reverse-flange-on-original-panel"
        if x.startswith("R24 |") and "bulkhead liner with service aperture" in x and y in {"part_00997","part_01019"}:
            return "liner-flange-on-pressure-return"
        if x=="R24 | door header with removable loom cover" and y in {"part_02276","part_02279"}:
            return "headrail-feet-on-roof-panels"
        if x.startswith("R24 |") and "door header curved load shoe" in x and y in {
            "part_00997","part_01019","part_02276","part_02279"}:
            return "corner-shoe-end-pads-on-upright-and-roof"
        if x.startswith("R24 |") and "door jamb with captured seal and rolled end" in x and y in {
            "part_00997","part_01000","part_01019","part_01022"}:
            return "fixed-folded-jamb-wrap-on-retained-upright"
        if x=="R24 | pressure door continuous fixed slide race" and y=="part_01041":
            return "fixed-slide-race-upper-land-on-retained-door-frame"
        if x=="Port access | drawn finger pocket" and y=="Port access | flush formed door":
            return "removable-cup-lip-on-access-panel"
        if x=="Interphone | coiled cable and return" and y=="Starboard | inner liner and returns to the retained outer facing":
            return "interphone-line-inspect-local-clearance"
    return "present-in-R22-compare-extent" if old else "new-contact-review"


def player_seam_views(scene, records):
    import r24_cabin
    views = dict(r24_cabin.CAMERAS)
    views["pilot-forward"] = ((725,0,187),(900,0,187),76.)
    points, owners = [], []
    for i,row in enumerate(records):
        cut = row["candidate"]
        if not cut:
            continue
        row["visibleSampledSeams"] = {}
        for p in cut.get("cutWitnessesCm",[cut["witnessCm"]]):
            points.append(p)
            owners.append(i)
    if not points:
        return
    points = np.array(points)
    owners = np.array(owners)
    for name,(eye,aim,fov) in views.items():
        eye, aim = (np.array(p)*[1.,-1.,1.] for p in (eye,aim))
        forward = fit.unit(aim-eye)
        right = fit.unit(np.cross([0.,0.,1.],forward))
        up = np.cross(forward,right)
        rays = points-eye
        z = rays@forward
        tan = math.tan(math.radians(fov/2))
        onscreen = (z > .15) & (abs(rays@right) <= z*tan) & (abs(rays@up) <= z*tan*9/16)
        indices = np.flatnonzero(onscreen)
        if not len(indices):
            continue
        targets = points[indices] - .025*rays[indices]/np.linalg.norm(rays[indices],axis=1)[:,None]
        first = ray_hits(scene,scene,eye,targets)
        for i,count in Counter(owners[indices[first==""]]).items():
            records[i]["visibleSampledSeams"][name] = count


def mark_readability(before, after):
    names = sorted(n for n in before if n.startswith("Line instruments | etched luminance"))
    if len(names) != 9:
        raise ValueError("Need all nine existing parts of the sun calibration glyph")
    # Use triangle interiors – an occlusion of shared corners alone doesn't establish loss of the mark.
    res = {}
    for name,eye in {"pilot":[725,0,187], "joint":[814,-131,150],"entry":[577,-56,174],
                     "calibration-service-front":[813,-80,112]}.items():
        res[name] = {}
        for version,scene in (("before",before),("after",after)):
            pts = np.concatenate([scene[n].t.mean(1) for n in names])
            hit = ray_hits(scene,scene.keys()-set(names),np.array(eye),pts)
            res[name][version] = {"visible":sum(not n for n in hit),"total":len(pts),
                                  "occludedBy":dict(Counter(n for n in hit if n))}
    return res


def apron_skirt_sections(cur):
    """Test whether an original sill return emerges ON THE FRONT of the new broad apron."""
    result = {}
    for n,p in cur.items():
        if "formed plenum apron" not in n:
            continue
        skirts = [k for k,q in cur.items() if k.startswith("Sill | turned underside") and
                  fit.box_distance(q.box,p.box)<EPS]
        scan = []
        for y in np.linspace(p.box[0,1]+.30,p.box[1,1]-.30,41):
            # Height limits from intersections with the actual triangles on this transverse station.
            ts = p.t[(p.t[:,:,1].min(1)<=y) & (p.t[:,:,1].max(1)>=y)]
            zs = [pt[2] for tri in ts for pt in fit.cut_by_plane(tri,tri[:,1]-y)]
            if not zs:
                continue
            for fraction in np.linspace(.10,.90,35):
                z = min(zs)+(max(zs)-min(zs))*fraction
                eye = (820,y,z)
                hit,_,ix,_ = p.tree.ray_cast(eye,(1,0,0),100)
                if ix is None:
                    continue
                for k in skirts:
                    q,_,j,_=cur[k].tree.ray_cast(eye,(1,0,0),100)
                    if j is not None:
                        scan.append({"y":float(y),"heightFraction":float(fraction),"aheadCm":hit.x-q.x,"skirt":k,
                                     "onSkirtCm":list(q),"onApronCm":list(hit)})
        ahead = [v for v in scan if v["aheadCm"] > .025]
        result[n] = {"overlapColumns":len(scan),"skirtAheadColumns":len(ahead),
                     "fractionRangeAhead":([min(v["heightFraction"] for v in ahead),max(v["heightFraction"] for v in ahead)]
                                           if ahead else None),
                     "deepest":max(ahead,key=lambda v:v["aheadCm"],default=None)}
    return result


def exposed_faces(before, after):
    """The moving thumb cap and outer pin thrust faces must still be accessible from their working side."""
    from detail_measure import deck as basis
    axis = basis(-1)[1][0]*[1.,-1.,1.]
    rows = read(OLD/"source-map.json")["objects"]
    result = {}
    for n,material,sign in (("Thumb button | ferrule and amber plunger","E2 | amber phenolic",1),
                            ("Throttle | visible shoulder pin and washer","E2 | turned stainless",-1),
                            ("Throttle | visible shoulder pin and washer.001","E2 | turned stainless",1)):
        offset = 0
        for key,_,count in next(r["primitiveRanges"] for r in rows if r["object"]==n):
            if key==material:
                points = before[n].t[offset:offset+count].mean(1)
                break
            offset += count
        else:
            raise ValueError(("Working face material missing",n))
        eye = points.mean(0)+axis*42*sign
        result[n] = {}
        for key,parts in (("R22",before),("R23",after)):
            moving = [k for k,p in parts.items() if p.parent=="throttle"]
            hit = ray_hits(parts,moving,eye,points)
            result[n][key] = {"material":material,"samples":len(hit),
                              "visibleWithinMovingGroup":sum(not x for x in hit),"coveredBy":dict(Counter(x for x in hit if x))}
    return result


def brow_sections(cur):
    wings = {n:p for n,p in cur.items() if n in ("R23 instrument | port cheek cap","R23 instrument | berth transition cap",
                                                  "R23 instrument | removable glare hood","R23 instrument | one piece pressed touring visor")}
    fixings = [n for n in cur if n.startswith("R23 instrument | bowed spring tongue")]
    neighbors = [n for n in cur if n.startswith(("Binnacle | flight top casting rolled impact edge",
                 "Bridge | flight eyebrow corner return","Bridge | flight rolled upper eyebrow"))]
    def z_at(p,x,y):
        hit,_,ix,_ = p.tree.ray_cast((x,y,172.),(0,0,-1.),65.)
        return hit.z if ix is not None else None
    roll, clips = {}, {}
    for n,p in wings.items():
        for k in neighbors:
            q = cur[k]
            low, high = np.maximum(p.box[0],q.box[0]),np.minimum(p.box[1],q.box[1])
            if np.any(low > high):
                continue
            overlap = []
            for y in np.linspace(low[1]+.01,high[1]-.01,41):
                for x in np.linspace(low[0]+.01,high[0]-.01,61):
                    top, rim = z_at(p,x,y),z_at(q,x,y)
                    if top is not None and rim is not None:
                        overlap.append([rim-top,x,y])
            if overlap:
                roll[n+" / "+k] = {"sampleColumns":len(overlap),"oldEdgeAboveByPointZeroFive":sum(d>.05 for d,_,_ in overlap),
                                    "maxOldEdgeOverNewCrownCmAndXY":np.round(max(overlap),4).tolist()}
    for n in fixings:
        p = cur[n]
        y0 = p.box.mean(0)[1]
        ahead = []
        for dy in (-.78,-.55,.55,.78):
            y = y0+dy
            by_x = []
            for x in np.linspace(p.box[0,0]+.02,p.box[1,0]-.02,81):
                clip = z_at(p,x,y)
                top = [h for q in wings.values() if (h:=z_at(q,x,y)) is not None]
                if top and clip is not None:
                    by_x.append([clip-max(top),x,y])
            ahead.extend(by_x)
        if ahead:
            clips[n] = {"columnsWithClipAndCap":len(ahead),"clipTopBelowCapByPointZeroFive":sum(d<-.05 for d,_,_ in ahead),
                        "clipTopAboveCapByPointZeroFive":sum(d>.05 for d,_,_ in ahead),
                        "lowestClipOverCapCmAndXY":np.round(min(ahead),4).tolist(),
                        "highestClipOverCapCmAndXY":np.round(max(ahead),4).tolist()}
    return {"edges":roll, "springClips":clips}


def seal_backs(cur, hull):
    report = {}
    for tag,sign,host in (("port",-1,"part_00997"),("starboard",1,"part_01019")):
        n = f"R24 | {tag} door pocket fixed wiper and head socket"
        results = []
        for z in np.linspace(cur[n].box[0,2]+.05,cur[n].box[1,2]-.05,61):
            samples = []
            for unsigned in np.arange(93.65,95.66,.10):
                y = sign*unsigned
                rear,_,i,_ = cur[n].tree.ray_cast((500,y,z),(-1,0,0),100.)
                wall,_,j,_ = hull[host].tree.ray_cast((400,y,z),(1,0,0),100.)
                if i is not None and j is not None:
                    samples.append(wall.x-rear.x)
            beds = [s for s in samples if -.15 < s < .01]
            results.append({"heightCm":round(z,3),"nearestBackingGapCm":round(min(samples),5) if samples else None,
                            "bearingColumns":len(beds)})
        report[tag] = {"cassette":n,"pocketWall":host,"gapSign":"positive = air; negative = seated into actual wall",
                       "sections":results,"unseatedHeights":[x["heightCm"] for x in results if not x["bearingColumns"]]}
    return report


def wall_shoes(cur):
    out = {}
    for x in (586.6,635.5):
        name = f"Starboard wall joint {int(x)} | lower formed receiver"
        p = cur[name]
        sections = []
        for z in np.linspace(p.box[0,2]+.05,p.box[1,2]-.05,63):
            host = ("Hull lining | CockpitWallReturnRight" if z<127 else
                    "Starboard | inner liner and returns to the retained outer facing")
            gaps, relief = [], []
            for dx in (-.8,-.4,0,.4,.8):
                loc = (x+dx,180.,z)
                rear,_,i,_ = p.tree.ray_cast((x+dx,252.,z),(0,-1,0),95)
                wall,_,j,_ = cur[host].tree.ray_cast(loc,(0,1,0),95)
                front,_,k,_ = p.tree.ray_cast(loc,(0,1,0),95)
                if i is not None and j is not None and k is not None:
                    gaps.append(wall.y-rear.y)
                    relief.append(wall.y-front.y)
            sections.append({"zCm":round(z,3),"host":host,"validColumns":len(gaps),
                             "gapCmRange":np.round([min(gaps),max(gaps)],4).tolist() if gaps else None,
                             "frontReliefCmRange":np.round([min(relief),max(relief)],4).tolist() if relief else None})
        out[name] = {"sections":sections,"unsupportedSections":[r["zCm"] for r in sections
                     if r["validColumns"]!=5 or r["gapCmRange"][0]>.10],
                     "basis":"5 central cross-sections at each of 63 heights on the actual lower return/upper web."}
    return out


def r23_disposition(row, brows):
    a,b = row["parts"]
    for fitting,other in ((a,b),(b,a)):
        if other.startswith("Line instruments | etched luminance"):
            return "blocker: calibration symbol buried by lower extractor shoe", "markReadability"
        if "formed plenum apron" in fitting:
            if other.startswith("Sill | turned underside"):
                return "blocker: original turned sill interrupts the broad face of the apron", "apronSections"
            return "assembly lap: top return meets the demist shelf's underside splice", "center_carrier.plenum_aprons / r14_brow_fit.trim_underlap"
        if fitting.startswith("R23 instrument | ") and ("cap" in fitting or "glare hood" in fitting):
            edge = brows["edges"].get(fitting+" / "+other)
            if edge:
                if edge["oldEdgeAboveByPointZeroFive"]:
                    return "unresolved: visible original eyebrow rises through the tapered termination", "browSections.edges"
                return "assembly lap: final cover fits over existing rolled instrument brow", "browSections.edges"
            if "expansion boot" in other:
                return "assembly lap: original expansion boot laps over the brow land", "r15_boot_terminal.PROFILE"
        if "bowed spring tongue" in fitting:
            return "assembly lap: sprung bridge lands on the two cap returns at the split", "center_carrier.mould_visor / browSections.springClips"
        if "forged pull with keyed overmould" in fitting and "curved end casting" in other:
            return "assembly lap: forged D pull enters its cheek at the two shoe roots", "center_carrier.cheek_handle; individual cross-section samples"
        if "chart keyboard raked socket" in fitting or "power drawer drawn shoulder" in fitting.lower():
            return "assembly lap: formed outer foot on worktop, inner return against original cassette/gasket", "wing_service.nav_cradle / port_coaming"
        if fitting.startswith("Navigation") and other.startswith("Navigation"):
            return "assembly lap: keyboard carrier/channel and cassette/gasket moved together on the same rigid pivot", "wing_service.nav_components / build"
        if "directional demist lip" in fitting and "pressed demist return" in other:
            return "assembly lap: directional outlet lip rooted in existing pressed perimeter", "center_carrier.demist_deflectors / field_station"
        if fitting.startswith("R23 | Port throttle"):
            return "assembly lap: existing moving boss/pin/button ferrule under the new sleeve", "wing_service.grip / throttleWorkingFaces"
    return "unresolved: source relationship not established", None


def r23_review():
    baseline = read(OUT/"clearance-r23.json")
    manifest = read(R23/"geometry-check-A.json")
    if sha(Path(bpy.data.filepath)) != baseline["modelSHA256"] or sha(OLD/"K01-helm.glb")!=baseline["R22GLB"]:
        raise ValueError("Different R23/R22")
    old = deck(OLD)
    cur,_,_ = scene_changes(old,manifest,None)
    plan = read(OLD/"shipping-flightdeck.json")
    hull = {n:Part(t,row["name"]) for n,t,row in measure.hull_objects(plan)}
    for side, leaves in fit.DOORS.items():
        for n in leaves:
            hull[n] = Part(hull[n].t+[0,45 if side=="positive" else -45,0],hull[n].module)
    rows = []
    for rec in baseline["staticContacts"]:
        if rec["kind"] != "new-contact-review":
            continue
        a,b = rec["parts"]
        cut = contacts(cur[a],cur[b],volumes=True)
        if not cut:
            raise ValueError(("Did not reproduce deferred contact",a,b))
        rows.append({"parts":[a,b], "candidate":cut})
    player_seam_views(cur|hull,rows)
    brows = brow_sections(cur)
    for row in rows:
        row["disposition"],row["basis"] = r23_disposition(row,brows)
    return {"stage":"r23-review","modelSHA256":baseline["modelSHA256"],"R22GLB":baseline["R22GLB"],
            "scope":"Deferred new-contact-review records only; excludes all 16 separately recorded fastener/cleat interferences.",
            "markReadability":mark_readability(old|hull,cur|hull),"apronSections":apron_skirt_sections(cur),
            "browSections":brows,"throttleWorkingFaces":exposed_faces(old,cur),
            "summary":dict(Counter(row["disposition"].split(":")[0] for row in rows)),
            "pairs":rows}


def gap_to_sheet(part, sheet):
    """Disjoint triangle surfaces: vertex/face both ways plus interior closest points of edges."""
    if part.tree.overlap(sheet.tree):
        return 0.
    dist = min(float(mesh.tree.find_nearest(pt)[3]) for a,mesh in ((part,sheet),(sheet,part))
               for pt in np.unique(a.t.reshape(-1,3),axis=0))
    a = part.t.reshape(-1,3).astype(float)
    e = np.roll(part.t,-1,axis=1).reshape(-1,3).astype(float)-a
    ee = np.einsum("ij,ij->i",e,e)
    for tri in sheet.t.astype(float):
        for p,q in zip(tri,np.roll(tri,-1,axis=0)):
            f = q-p
            ff = f@f
            ef = e@f
            det = ee*ff-ef*ef
            v = a-p
            ev = np.einsum("ij,ij->i",e,v)
            fv = v@f
            valid = det>1e-11
            safe = np.where(valid,det,1)
            s,t = (ef*fv-ff*ev)/safe,(ee*fv-ef*ev)/safe
            mask = valid & (s>0) & (s<1) & (t>0) & (t<1)
            if mask.any():
                gaps = v[mask]+e[mask]*s[mask,None]-f*t[mask,None]
                dist=min(dist,float(np.linalg.norm(gaps,axis=1).min()))
    return round(dist,5)


def binnacle_refit_review():
    """Run only the new forming operation in the reopened R2. Never save a scene or export a cabin."""
    import preview
    import r24_binnacle_refit as refit
    import r24_controls
    expected = "32c6b8dffb1217d0c0e346d3e9bc1adc241fce9b385bd9f0ec02681ced697d9c"
    if sha(Path(bpy.data.filepath)) != expected:
        raise ValueError("Expected the saved R24-r2 baseline; use final audit for an assembled successor")
    old = deck(OLD)
    hull = {n:Part(t,r["name"]) for n,t,r in measure.hull_objects(read(OLD/"shipping-flightdeck.json"))}
    # Reimporting the full cabin here would repeat the assembly owner's work.
    # Read the actual r2 reference and use its cumulative *different* A/B inventories.
    baseline = {}
    for variant in ("A","B"):
        preview.select_visor(variant=="B")
        m = read(OUT/f"assembly-{variant}.json")
        baseline[variant],_,_ = scene_changes(old,m,None)
    preview.select_visor(False)
    cap,cap_source_check = r24_controls.form_cap_end()
    changes = refit.build()
    names = {r["object"] for r in changes}
    result = {"stage":"refit-review","modelSHA256":expected,"scriptSHA256":sha(HERE/"r24_binnacle_refit.py"),
              "returnedRows":changes,"variants":{},"scope":"Reopened R2 + the seven new shapes and the assembly owner's A-only cap fix. No whole-cabin build/export/save.",
              "capRefitSourceSHA256":sha(HERE/"r24_controls.py"),"assemblyOwnersACapCheck":cap_source_check}
    for variant,base in baseline.items():
        preview.select_visor(variant=="B")
        cur = base.copy()
        tested = names | ({cap["object"]} if variant=="A" else set())
        for name in tested:
            obj = bpy.data.objects[name]
            cur[name] = Part(evaluated(obj,bpy.context.evaluated_depsgraph_get()),cur[name].module)
        before,after = base|hull,cur|hull
        pre = static_contacts(before,tested)
        post = static_contacts(after,tested)
        forbidden_old = [pair for pair in pre if any("formed plenum apron" in n for n in pair)
                         and any(n.startswith("Sill | turned underside") for n in pair)]
        sheet_gaps = {" / ".join(pair):gap_to_sheet(cur[pair[0]],cur[pair[1]]) for pair in forbidden_old}
        apron_seats = {}
        for n in names:
            if "formed plenum apron" in n:
                apron_seats[n] = [other for pair in post if n in pair for other in pair
                                  if other.startswith("Instrument joint | removable demist shelf") or "formed service saddle" in other]
        glyph = mark_readability(old|hull,after)
        # A cylinder about the real spindle, large enough for a fingertip on
        # each side. Test the rotationally invariant bound against the three
        # refitted handle objects using every emitted triangle.
        spindle = bpy.data.objects["Line instruments | trim spindle"].matrix_world
        centre = np.asarray(spindle.translation)*[1,-1,1]
        axis = fit.unit(np.asarray(spindle.to_3x3().col[2])*[1,-1,1])
        dial = cur["Line instruments | service luminance trim"].t.reshape(-1,3)-centre
        radius = np.linalg.norm(np.cross(dial,axis),axis=1).max()
        zlo, zhi = (dial@axis).min(), (dial@axis).max()
        reach = {}
        for n in names:
            if "formed plenum apron" in n:
                continue
            # For each triangle, distance to axis at a vertex minus its maximum
            # possible travel to the triangle interior is a conservative bound.
            t = cur[n].t-centre
            height = t @ axis
            t = t[(height.min(1)<=zhi+3)&(height.max(1)>=zlo-.2)]
            if len(t):
                # Project the triangles to the spindle's perpendicular plane.
                u=fit.unit(np.cross(axis,[0.,0.,1.]))
                v=np.cross(axis,u)
                q=np.stack((t@u,t@v),axis=2)
                edges=np.roll(q,-1,axis=1)-q
                factors=np.clip(-np.sum(q*edges,axis=2)/np.maximum(1e-20,np.sum(edges*edges,axis=2)),0,1)
                nearest=np.linalg.norm(q+edges*factors[:,:,None],axis=2).min(1)
                cross=q[:,:,0]*edges[:,:,1]-q[:,:,1]*edges[:,:,0]
                inside=((cross.min(1)>1e-9)|(cross.max(1)<-1e-9))
                nearest[inside]=0
                reach[n]=round(float(nearest.min()-radius),4)
            else:
                reach[n]=None
        ref = read(R23.parent/"fit.json")
        rays = eyes(after,tested,ref)
        lcd = {f"{k} {d}":int((hits!="").sum()) for k,d,hits,_,_ in rays if k.startswith("LCD")}
        support = {}
        for pair in post:
            if any("flight keyed mounting shoe" in n for n in pair):
                support[" / ".join(pair)] = post[pair]
        result["variants"][variant] = {
            "r2EightOriginalCrossings":forbidden_old,
            "remainingOldSkirtPairs":[pair for pair in forbidden_old if pair in post],
            "minimumTriangleSurfaceGapsToOriginalSillCm":sheet_gaps,
            "introducedPairs":[pair for pair in post if pair not in pre],
            "apronSupports":apron_seats, "sillFaceSections":apron_skirt_sections(cur),
            "remainingPlenumCleatCuts":[pair for pair in post if "plenum-fastener-bay-interference"==classification(*pair,None,post[pair])],
            "remainingCalibrationContacts":[pair for pair in post if any("etched luminance" in n for n in pair)],
            "glyph":glyph,"spindleWorkingRadiusCm":float(radius),"gripClearBeyondDialCm":reach,
            "shoeContactPairs":support,"changedGeometryInEyeToLCD":lcd,
            "browSections":brow_sections(cur)}
        data = result["variants"][variant]
        data["verifiedSevenCommonShapes"] = bool(len(forbidden_old)==8 and not data["remainingOldSkirtPairs"]
             and not data["remainingPlenumCleatCuts"] and not data["remainingCalibrationContacts"]
             and all(v>0.05 for v in sheet_gaps.values()) and all(len(s)==2 for s in apron_seats.values())
             and all(v["after"]["visible"]==v["after"]["total"] for v in glyph.values())
             and min(v for v in reach.values() if v is not None)>2 and not any(lcd.values())
             and not any(set(pair)&names for pair in data["introducedPairs"]))
        data["refitTriangleSHA256"] = {n:hashlib.sha256(cur[n].t.tobytes()).hexdigest() for n in sorted(names)}
        data["verifiedBrowEnds"] = not visor_failures(data["browSections"],variant)
    return result


def visor_failures(sections,variant):
    n = "R23 instrument | "+("berth transition cap" if variant=="A" else "one piece pressed touring visor")
    result = []
    for other in ("Bridge | flight eyebrow corner return.001","Bridge | flight rolled upper eyebrow"):
        pair = n+" / "+other
        row = sections["edges"].get(pair)
        if not row or not row["sampleColumns"] or row["maxOldEdgeOverNewCrownCmAndXY"][0] > -.01:
            result.append(pair)
    return result


def contact_closeout():
    """Connect the frozen GLB, exact edited triangles, and earlier joint-by-joint review."""
    import preview
    raw = read(OUT/"clearance.json")
    m = read(OUT/"assembly-A.json")
    if (raw["stage"]!="final" or raw["candidateGLB"]!=sha(NEW/"K01-helm.glb") or
            raw["modelSHA256"]!=m["sha256"] or m["sha256"]!=sha(Path(bpy.data.filepath))):
        raise ValueError("Not the audited export")
    refit = read(OUT/"clearance-refit-review.json")
    predecessor = next(p for p in OUT.glob("clearance-*.json") if
                       p.name=="clearance-ba2984289637.json")
    previous = read(predecessor)
    if previous["modelSHA256"]!=refit["modelSHA256"] or previous["stage"]!="final":
        raise ValueError("Wrong R2 reference")
    old = deck(OLD)
    current = deck(NEW)
    plan = read(OLD/"shipping-flightdeck.json")
    hull = {n:Part(t,r["name"]) for n,t,r in measure.hull_objects(plan)}
    seven = {r["object"] for r in refit["returnedRows"]}
    source_variants = {}
    for variant in ("A","B"):
        preview.select_visor(variant=="B")
        manifest = read(OUT/f"assembly-{variant}.json")
        if manifest["sha256"] != m["sha256"]:
            raise ValueError("Pressings reference different sources")
        src,_,_ = scene_changes(old,manifest,None)
        same_seven = all(hashlib.sha256(src[n].t.tobytes()).hexdigest()==
                         refit["variants"][variant]["refitTriangleSHA256"][n] for n in seven)
        brow = brow_sections(src)
        source_variants[variant] = {"sevenMatchReviewedGeometry":same_seven, "browFailures":visor_failures(brow,variant),
                                    "browSections":brow}
    preview.select_visor(False)
    graph = bpy.context.evaluated_depsgraph_get()
    export_errors = {}
    for n in seven|{"R23 instrument | berth transition cap"}:
        obj = bpy.data.objects[n]
        ev = obj.evaluated_get(graph)
        mesh = ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            slots = np.array([mesh.polygons[t.polygon_index].material_index for t in mesh.loop_triangles])
            order = np.argsort(slots,kind="stable")
        finally:
            ev.to_mesh_clear()
        src = evaluated(obj,graph)[order]
        if ev.matrix_world.to_3x3().determinant()<0:
            src=src[:,[0,2,1]]
        t = current[n].t
        if src.shape!=t.shape:
            raise ValueError(("Triangle count differs",n))
        export_errors[n] = float(np.linalg.norm(t-src,axis=2).max())
    old_pairs = {tuple(x["parts"]):x for x in previous["staticContacts"] if x["candidate"]}
    hull_pairs = []
    additions = []
    for row in raw["staticContacts"]:
        if not row["candidate"]:
            continue
        pair = tuple(row["parts"])
        prior = old_pairs.get(pair)
        if prior is None:
            additions.append(pair)
        if not row["retainedHull"]:
            continue
        n = next(n for n in pair if n in current)
        h = next(n for n in pair if n in hull)
        same = (prior is not None and prior["candidate"].get("touchingFacesAtMicronSHA256") is not None and
                prior["candidate"]["touchingFacesAtMicronSHA256"]==row["candidate"].get("touchingFacesAtMicronSHA256"))
        entry = {"parts":pair, "kind":row["kind"],"presentInR2":prior is not None,"sameTouchingFacesVsR2":same,
                 "alreadyTouchedInR22":bool(row["R22"]), "visibleSampledSeams":row["visibleSampledSeams"],
                 "outsideWitnesses":row["outsideVisibleWitnesses"]}
        if "door pocket fixed wiper and head socket" in n:
            entry["kind"]="Measured 0.04 cm pressure-door cassette bearing on original pocket wall, see sealBacks"
        if row["R22"] and n in old and not row.get("sameTouchingFacesAsR23"):
            # The wall pressing is retriangulated, so comparing just triangle
            # identities can overstate movement. Measure all actual cuts
            # against the former installed R22 fitting, not its bounds.
            distances = []
            for i,j in current[n].tree.overlap(hull[h].tree):
                ps = fit.intersection(current[n].t[i].astype(float),hull[h].t[j].astype(float))
                if ps:
                    distances.extend(float(old[n].tree.find_nearest(p)[3]) for p in [*ps,np.mean(ps,axis=0)])
            entry["R22FittingAtCurrentCut"] = {"points":len(distances),"maxDistanceCm":max(distances,default=None)}
        hull_pairs.append(entry)
    missing = raw["confirmedOrUnresolvedBlockers"].copy()
    if additions:
        missing.append("Unreviewed new R3 contact: see addedPairsVsR2")
    if any(err>.002 for err in export_errors.values()) or any(
            not v["sevenMatchReviewedGeometry"] or v["browFailures"] for v in source_variants.values()):
        missing.append("Frozen triangles / source variants differ from reviewed geometry")
    former_skirts = refit["variants"]["A"]["r2EightOriginalCrossings"]
    gaps = {" / ".join(pair):gap_to_sheet(current[pair[0]],current[pair[1]]) for pair in former_skirts}
    if min(gaps.values())<=0:
        missing.append("Sill still intersects refitted apron")
    return {"stage":"contact-closeout","modelSHA256":m["sha256"],"candidateGLB":raw["candidateGLB"],
            "manifestSHA256":raw["manifestSHA256"], "finalAuditSHA256":sha(OUT/"clearance.json"),
            "R2FinalAudit":predecessor.name,"R2GLB":previous["candidateGLB"],
            "variantChecksFromReopenedR3":source_variants,"maxPointErrorByFinalObjectCm":export_errors,
            "minimumFinalSillGapsCm":gaps,"addedPairsVsR2":additions,"retainedHullPairs":hull_pairs,
            "confirmedOrUnresolvedBlockers":missing,
            "scope":"Final A export vs R22 and R2; B reopened source only. Nonempty engineered joints, hollow-space limits and player-view cut witnesses remain in the final audit."}


def clamp_beds(cur, hull):
    parts = {n:p for n,p in cur.items() if n.startswith("R24 windscreen | ")}
    if len(parts) != 7:
        raise ValueError(("Expected seven separately exported internal frame clamps", sorted(parts)))
    pane = hull["part_01822"].t
    normals = np.cross(pane[:,1]-pane[:,0],pane[:,2]-pane[:,0])
    largest = int(np.argmax(np.linalg.norm(normals,axis=1)))
    normal = fit.unit(normals[largest])
    if np.dot(normal, np.array([725,0,187])-pane[largest].mean(0)) < 0:
        normal = -normal
    frame = hull["part_01838"].tree
    data = {}
    for n,p in parts.items():
        points = np.concatenate([p.t.reshape(-1,3),p.t.mean(1),(p.t[:,0]+p.t[:,1])/2,
                                 (p.t[:,1]+p.t[:,2])/2,(p.t[:,2]+p.t[:,0])/2])
        points = np.unique(points,axis=0)
        gaps = []
        unsupported = 0
        for pt in points:
            hit,_,ix,_ = frame.ray_cast(pt+60.*normal,-normal,130.)
            if ix is None:
                unsupported += 1
            else:
                gaps.append(float(np.dot(pt-np.array(hit),normal)))
        data[n] = {"frame":"part_01838","vertexEdgeMidpointAndFaceCentreSamples":len(points),
                   "noFrameBehind":unsupported,
                   "heightInwardFromOriginalFrameCm":[round(min(gaps),5),round(max(gaps),5)] if gaps else None,
                   "withinPointOneCmOfBed":sum(abs(g)<.10 for g in gaps)}
    return data


def roof_head_sections(hull):
    # Cut the REAL window-head triangles by transverse planes through the two
    # forward roof skins. Bounds of the whole transverse beam cannot locate
    # its angled edge accurately enough to trim a sheet.
    tris = hull["part_00129"].t.astype(float)
    samples = []
    for y in [-114,-105,-96,-87,-78,-69,-60,60,69,78,87,96,105,114]:
        xs = []
        for tri in tris:
            cuts = fit.cut_by_plane(tri,tri[:,1]-y)
            if not cuts:
                continue
            for pt in cuts:
                if 239.5 <= pt[2] <= 242.6:
                    xs.append(pt[0])
            for p,q in zip(cuts,cuts[1:]):
                for z in (239.5,242.6):
                    if min(p[2],q[2]) < z < max(p[2],q[2]):
                        xs.append(p[0]+(q[0]-p[0])*(z-p[2])/(q[2]-p[2]))
        if xs:
            samples.append({"yCm":y,"beamXRangeInLinerZBandCm":np.round([min(xs),max(xs)],4).tolist()})
    return {"beam":"part_00129","zBandCm":[239.5,242.6],"sections":samples}


def starboard_web_review(scene):
    """Quantify the retained web vs remodelled facing even if BVH skips parallel faces."""
    names = ("Sidewall | pierced continuous inner web","Starboard | inner liner and returns to the retained outer facing")
    plane = 221.25
    cross = Counter()
    for i,j in scene[names[0]].tree.overlap(scene[names[1]].tree):
        ta,tb = scene[names[0]].t[i].astype(float),scene[names[1]].t[j].astype(float)
        ps = fit.intersection(ta,tb)
        if not ps:
            continue
        na = fit.unit(np.cross(ta[1]-ta[0],ta[2]-ta[0]))
        nb = fit.unit(np.cross(tb[1]-tb[0],tb[2]-tb[0]))
        da,db = (ta-tb[0])@nb,(tb-ta[0])@na
        if (da.min() < -EPS and da.max() > EPS and db.min() < -EPS and db.max() > EPS):
            cross["bothPlanesProperlyStraddled"] += 1
        elif np.linalg.norm(np.cross(na,nb)) < EPS:
            cross["coplanar"] += 1
        else:
            cross["edgeOrVertexOnly"] += 1
    a,b = (scene[n].t.astype(float) for n in names)
    a,b = (t[np.max(abs(t[:,:,1]-plane),axis=1) < .001] for t in (a,b))
    lower, upper = b[:,:,[0,2]].min(1), b[:,:,[0,2]].max(1)
    areas = Counter()
    points = []
    for tri in a:
        lo, hi = tri[:,[0,2]].min(0), tri[:,[0,2]].max(0)
        for i in np.flatnonzero(((lower <= hi+EPS)&(upper >= lo-EPS)).all(1)):
            t = b[i].copy()
            t[:,1] = tri[0,1]
            clip = fit.intersection(tri,t)
            if len(clip) < 3:
                continue
            x,z = np.array(clip)[:,[0,2]].T
            area = abs(np.dot(x,np.roll(z,1))-np.dot(z,np.roll(x,1)))/2
            if area < 1e-5:
                continue
            normals = np.cross(tri[1]-tri[0],tri[2]-tri[0])[1] * np.cross(t[1]-t[0],t[2]-t[0])[1]
            areas["sameWindingCm2" if normals>0 else "oppositeWindingCm2"] += area
            points.append(np.array(clip).mean(0))
    cable = "Interphone | coiled cable and return"
    # Normal cross-sections cover the entire local cut and its surroundings.
    bits = []
    for x in np.arange(641.50,642.65,.04):
        for z in np.arange(150.7,152.05,.04):
            origin = (x,200.,z)
            cable_hits = []
            step = np.array(origin)
            for _ in range(32):
                hit,_,ix,_ = scene[cable].tree.ray_cast(step,(0,1,0),40.)
                if ix is None:
                    break
                cable_hits.append(hit.y)
                step = np.array(hit)+[0,.001,0]
            wall,_,ix,_ = scene[names[1]].tree.ray_cast(origin,(0,1,0),40.)
            if len(cable_hits)>=2 and ix is not None:
                bits.append({"x":round(x,3),"z":round(z,3),"wall":wall.y,
                             "front":min(cable_hits),"back":max(cable_hits)})
    buried = [r for r in bits if r["back"]>r["wall"]+.002]
    blocked = [r for r in bits if r["front"]>r["wall"]+.002]
    return {"actualWebFacingTriangles":dict(cross),"coplanarProjectedPairwiseAreaCm2":dict(areas),"coplanarCutSamples":len(points),
            "cableNormalCrossSections":len(bits),"someCableBehindNewWall":len(buried),
            "wholeCableBehindWall":len(blocked),
            "maxCableBackBeyondInnerLinerCm":max([r["back"]-r["wall"] for r in buried], default=0.),
            "maxWholeCableHiddenDepthCm":max([r["front"]-r["wall"] for r in blocked],default=0.),
            "worstLocalSection":max(buried,key=lambda r:r["back"]-r["wall"],default=None)}


def apron_regression(after, r23):
    expected = [x for x in r23["staticContacts"] if x["candidate"] and
                x.get("kind")=="plenum-fastener-bay-interference"]
    if len(expected) != 16 or sum(any("pickup for demister lip" in n or "splayed demister support" in n
                                       for n in x["parts"]) for x in expected)!=8:
        raise ValueError("R23 independent control must reproduce 8 cleat + 8 head/cup crossings")
    return [{"parts":x["parts"],"R23Witness":x["candidate"],"candidate":after.get(tuple(x["parts"]))}
            for x in expected]


def outer_exposure(parts, old, pair, sample):
    """Look for a fitting seen ahead of its original hull on OUTSIDE cross-sections.
    A positive means an exterior witness, not that all surrounding material is solid.
    """
    n = next(k for k in pair if not k.startswith("part_"))
    hull_name = next(k for k in pair if k != n)
    names = sorted(parts)
    boxes = np.array([parts[k].box for k in names])
    original_names = sorted(old)
    old_boxes = np.array([old[k].box for k in original_names])
    def leading(scene, labels, bbs, origin, direction, cross):
        domain = ((bbs[:,0,cross] <= origin[cross]+EPS) &
                  (bbs[:,1,cross] >= origin[cross]-EPS)).all(1)
        nearest = 5000.
        who = ""
        for i in np.flatnonzero(domain):
            _, _, ix, d = scene[labels[i]].tree.ray_cast(origin, direction, nearest)
            if ix is not None:
                who, nearest = labels[i], d
        return who, nearest
    point = np.array(sample["witnessCm"])
    hits = []
    for axis,sign in ((1,1 if point[1]>0 else -1),(2,1),(2,-1)):
        cross = [i for i in range(3) if i != axis]
        direction = np.eye(3)[axis]*-sign
        for u,v in ((0.,0.),(.3,.3),(.3,-.3),(-.3,.3),(-.3,-.3),(1.,0.),(-1.,0.),(0.,1.),(0.,-1.)):
            eye = point.copy()
            eye[axis] += 1800.*sign
            eye[cross] += [u,v]
            new_name,new_depth = leading(parts,names,boxes,eye,direction,cross)
            if new_name == n:
                old_name,old_depth = leading(old,original_names,old_boxes,eye,direction,cross)
                # A protrusion requires the original retained solid behind the
                # fitting on this ray; an empty aperture isn't a penetration.
                _,_,ix,hull_depth = parts[hull_name].tree.ray_cast(eye,direction)
                if ix is not None and hull_depth-new_depth > .02:
                    hits.append({"axis":"XYZ"[axis],"fromSign":sign,"firstBefore":old_name,
                                 "newLeadOverHullCm":round(hull_depth-new_depth,4),
                                 "outwardChangeCm":round(old_depth-new_depth,4) if old_name else None,
                                 "onFittingCm":(eye+new_depth*direction).round(4).tolist()})
    return hits


def check_protected_anchors(cur, old, ref):
    screens = {p.module.removeprefix("Screen "):n for n,p in cur.items() if p.module.startswith("Screen ")}
    if set(screens) != set(ref["screens"]):
        raise ValueError("Four original LCDs required")
    for role,n in screens.items():
        if not np.array_equal(cur[n].t,old[n].t):
            raise ValueError(("Screen mesh changed",role))
        corners = ref["screens"][role]["lcdCornersUV00_10_11_01"]
        if any(np.linalg.norm(cur[n].t.reshape(-1,3)-c,axis=1).min() > .002 for c in corners):
            raise ValueError(("Screen ray target off emitted LCD",role))


def audit(stage):
    ref = read(R23.parent / "fit.json")
    old_sha = sha(OLD/"K01-helm.glb")
    if old_sha != ref["baseline"]["glbSHA256"]:
        raise ValueError("R22 GLB not the measured desktop baseline")
    model = R23/"K01-R23.blend" if stage == "r23" else OUT/"K01-R24.blend"
    manifest_path = R23/"geometry-check-A.json" if stage == "r23" else OUT/"assembly-A.json"
    manifest = read(manifest_path)
    model_sha = sha(model)
    if Path(bpy.data.filepath).resolve() != model.resolve():
        raise ValueError("Wrong editable assembly")
    if stage == "r23" and manifest["modelSHA256"] != model_sha:
        raise ValueError("R23 preflight manifest mismatch")
    if stage != "r23" and (manifest["sha256"] != model_sha or manifest["variant"] != "A"
                           or manifest["baseSourceSHA256"] != ref["baseline"]["blendSHA256"]):
        raise ValueError("R24 assembly identity or selected variant mismatch")
    plan = read(OLD/"shipping-flightdeck.json")
    new_sha = None
    if stage == "final":
        if read(NEW/"source-map.json")["sha256"] != model_sha:
            raise ValueError("native-r24/source-map.json does not describe the current R24 .blend")
        if (NEW/"shipping-flightdeck.json").is_file():
            new_plan = read(NEW/"shipping-flightdeck.json")
            for k in ("anchorOrigin", "displays", "retire", "solidEquipment"):
                if plan[k] != new_plan[k]:
                    raise ValueError(("Runtime placement differs from R22", k))
        new_sha = sha(NEW/"K01-helm.glb")
    print("Reading installed and candidate surfaces", flush=True)
    old = deck(OLD)
    cur, edits, undeclared = scene_changes(old, manifest, deck(NEW) if new_sha else None)
    check_protected_anchors(cur,old,ref)
    changed = edits | (old.keys()-cur.keys())
    hull = {n:Part(t, row["name"]) for n,t,row in measure.hull_objects(plan)}
    if any(n not in hull for n in fit.WINDSCREENS + sum(fit.DOORS.values(), [])):
        raise ValueError("Incomplete retained hull")
    static_hull = {n:p for n,p in hull.items() if n not in sum(fit.DOORS.values(), [])}
    print("Checking static neighbours and retained hull:",len(edits),"changed objects", flush=True)
    before = static_contacts(old | static_hull, changed)
    after = static_contacts(cur | static_hull, edits)
    print("Checking real opening, route and moving controls", flush=True)
    old_door = doors_and_entry(old, hull)
    new_door = doors_and_entry(cur, hull)
    old_throttle = throttle(old, changed)
    new_throttle = throttle(cur, changed)
    old_controls = other_controls(old | static_hull, changed)
    new_controls = other_controls(cur | static_hull, changed)
    pedals = pedal_motion(old,cur,static_hull,changed) if stage!="r23" else None
    beds = clamp_beds(cur,hull) if stage!="r23" else {}
    apron = []
    r23_contacts = {}
    r23_edits = set()
    current_local = []
    if stage != "r23":
        r23 = read(OUT/"clearance-r23.json")
        if r23["modelSHA256"] != manifest["previewBaselineSHA256"] or r23["R22GLB"] != old_sha:
            raise ValueError("Unrelated R23 preflight comparison")
        apron = apron_regression(after,r23)
        r23_contacts = {tuple(r["parts"]):r["candidate"] for r in r23["staticContacts"]}
        r23_edits = set(r23["geometryChanges"])
        local = read(OUT/"changes-r24.json")
        if local["sha256"]!=model_sha or local["baseSourceSHA256"]!=r23["modelSHA256"]:
            raise ValueError("Unrelated local R24 change list")
        current_local = [r["object"] for r in local["changes"]]
    wall = {k:starboard_web_review(scene) for k,scene in (("R22",old),("candidate",cur))} if stage!="r23" else {}
    backs = seal_backs(cur,hull) if stage!="r23" else {}
    shoes = wall_shoes(cur) if stage!="r23" else {}
    calibration = mark_readability(old|static_hull,cur|static_hull) if stage!="r23" else {}
    apron_fronts = apron_skirt_sections(cur) if stage!="r23" else {}
    visor = brow_sections(cur) if stage!="r23" else {}
    print("Checking sightlines", flush=True)
    base_eyes = eyes(old | static_hull, changed, ref)
    new_eyes = eyes(cur | static_hull, edits, ref)
    sight = []
    old_scene = old | static_hull
    for (k,d,a,eye,points), (_,_,b,_,_) in zip(base_eyes, new_eyes):
        fresh = (a == "") & (b != "")
        masked = np.array([],dtype=object)
        if fresh.any():
            masked = ray_hits(old_scene,old_scene.keys()-changed,eye,points[fresh])
        sight.append({"target":k,"eyeOffsetCm":d,"samples":len(a), "R22ChangedPartsBlock":int((a!="").sum()),
                      "candidateChangedPartsBlock":int((b!="").sum()),
                      "newlyBlockedByChangedParts":dict(Counter(b[fresh])),
                      "previouslyMaskedBy":dict(Counter(masked[masked!=""])),
                      "newlyBlockedOnPreviouslyClearRays":dict(Counter(b[fresh][masked==""]))})
    records = []
    for pair in sorted(before.keys() | after.keys()):
        a,b = pair
        row = {"parts":pair, "R22":before.get(pair), "candidate":after.get(pair),
               "retainedHull":a in hull or b in hull,
               "kind":classification(a,b,before.get(pair),after.get(pair))}
        if stage != "r23":
            prev = r23_contacts.get(pair) if set(pair)&r23_edits else before.get(pair)
            row["hadContactInR23"] = bool(prev)
            row["localR24Pair"] = bool(set(pair).intersection(current_local))
            if prev and pair in after:
                previous_faces = prev.get("touchingFacesAtMicronSHA256")
                row["sameTouchingFacesAsR23"] = bool(previous_faces and previous_faces==after[pair].get("touchingFacesAtMicronSHA256"))
        if pair in after and row["retainedHull"]:
            row["outsideVisibleWitnesses"] = outer_exposure(cur|static_hull,old|static_hull,pair,after[pair])
        records.append(row)
    if stage!="r23":
        closed = dict(hull)
        for side,leaves in fit.DOORS.items():
            for n in leaves:
                closed[n] = Part(hull[n].t+[0,45 if side=="positive" else -45,0],hull[n].module)
        player_seam_views(cur|closed,records)
    failures = [str(r["parts"]) for r in records if r["kind"] in (
        "protected-surface","plenum-fastener-bay-interference","unexpected-windscreen-neighbour")]
    roof_intrusions = [r["parts"] for r in records if r["candidate"] and
                       any("roof liner 3 with turned service lip" in n for n in r["parts"])
                       and "part_00129" in r["parts"]]
    failures.extend("Front roof liner crosses retained window header: "+str(pair) for pair in roof_intrusions)
    if wall and wall["candidate"]["maxCableBackBeyondInnerLinerCm"] > wall["R22"]["maxCableBackBeyondInnerLinerCm"]+.002:
        failures.append("Right liner displaces the original interphone coiled cable envelope")
    for label, data in backs.items():
        if data["unseatedHeights"]:
            failures.append("Pressure door cassette not seated against pocket wall: "+label)
    for n,data in shoes.items():
        if data["unsupportedSections"]:
            failures.append("Check formed wall-joint backing: "+n)
    if any(v["before"]["visible"] and not v["after"]["visible"] for v in calibration.values()):
        failures.append("Existing luminance marker obscured")
    if visor:
        failures += ["Retained eyebrow termination not below cap: "+pair for pair in visor_failures(visor,"A")]
    for n,sections in apron_fronts.items():
        if sections["skirtAheadColumns"] and any(n in pair and any(x.startswith("Sill | turned underside") for x in pair) for pair in after):
            failures.append("Original sill intersects and projects ahead of "+n)
    for n,bed in beds.items():
        if bed["noFrameBehind"] or not bed["withinPointOneCmOfBed"] or bed["heightInwardFromOriginalFrameCm"][0] < -.01:
            failures.append("Inspect inner frame bed: "+n)
    failures += [str(r["parts"]) for r in records if any(
        (w["outwardChangeCm"] or 0) > .02 for w in r.get("outsideVisibleWitnesses",[]))]
    if undeclared or new_door["openAperturePrismIntruders"] or new_door["openApproach"]["candidateOrRetainedHits"]:
        failures.append("Undeclared geometry changes / crew approach")
    if any(x["sweptTriangleHits"] for x in new_door["pressureDoor"].values()):
        failures.append("Pressure-door swept triangle hits")
    if new_throttle["contacts"]:
        failures.append("Throttle moving/fixed contacts: compare with R22")
    if pedals and any(r["version"]=="candidate" for r in pedals["changedPartsContactRecords"]):
        failures.append("Inspect moving pedal contacts vs R22")
    if any(x["newlyBlockedOnPreviouslyClearRays"] and x["target"].startswith("LCD ") for x in sight):
        failures.append("New eye-to-LCD changed-part obstruction")
    local_review = [r["parts"] for r in records if r["candidate"] and r.get("localR24Pair")
                    and r["kind"] in ("new-contact-review","present-in-R22-compare-extent")
                    and not r.get("sameTouchingFacesAsR23")]
    result = {"stage":stage,"units":"K01 UE ship-local cm (+X forward,+Y starboard,+Z up)",
              "modelSHA256":model_sha,"manifestSHA256":sha(manifest_path),"R22GLB":old_sha,
              "candidateGLB":new_sha,"candidateObjects":len(cur),"retainedHullParts":len(hull),
              "candidateTriangles":sum(len(p.t) for p in cur.values()),"geometryChanges":sorted(changed),
              "undeclaredChanges":undeclared, "staticContacts":records,
              "R22Entry":old_door,"candidateEntry":new_door,"R22Throttle":old_throttle,
              "candidateThrottle":new_throttle,"R22OtherControls":old_controls,
              "candidateOtherControls":new_controls,"pedalMotion":pedals,"sightlines":sight,
              "plenumRegression":apron,"windscreenClampBeds":beds,
              "frontRoofHeader":{"candidateInterference":roof_intrusions,**roof_head_sections(hull)},
              "starboardLinerAndCable":wall,
              "sealBacks":backs,"wallJointShoes":shoes,"calibrationMark":calibration,"formedApronFaceSections":apron_fronts,
              "activeVisorSections":visor,
              "confirmedOrUnresolvedBlockers":failures,"contactTypes":dict(Counter(r["kind"] for r in records)),
              "localContactsForReview":local_review,
              "disposition": "blocked" if failures else "contact review required" if local_review else "checked within reported limits",
              "limits":["Changed fitting vs all other emitted fittings and retained nearby render meshes, both directions. Existing R22 unchanged pairs are outside the differential.",
                        "A slice or mating seam is not a numerical penetration depth. Witnesses sample exact cuts. Disjoint boundary pairs additionally test component samples inside closed meshes; buried fragments of disconnected open meshes are not certified.",
                        "VisibleSampledSeams = contact witnesses seen within the named normal player frusta against the complete nearby opaque hull and deck in closed-door pose. Stops 0.025 cm short of seam; no visible sampled witness does not prove an invisible seam.",
                        "Changed-part eye rays screened against the retained opaque R22 geometry on newly obscured samples. Transmissive covers are not masks. Window tests include the embedded periphery. No arbitrary eye positions.",
                        "Rest geometry + independent author motion envelopes; not cooked pawn/physics, human reach or runtime animation. Unresolved bounds do not prove contact. New-contact-review needs individual disposition."]}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("r23","r23-review","refit-review","r24-source","final","contact-closeout"), default="final")
    inside = "--" in sys.argv
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if inside else None)
    model = R23/"K01-R23.blend" if args.stage.startswith("r23") else OUT/"K01-R24.blend"
    if not inside:
        if not model.is_file():
            parser.exit(2, f"Missing {model}\n")
        run = subprocess.run([str(BLENDER),"-b",str(model),"-t","2","--python-exit-code","1",
                              "-P",str(Path(__file__).resolve()),"--","--stage",args.stage],
                             creationflags=subprocess.CREATE_NO_WINDOW,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        print(run.stdout.decode("utf8", errors="replace"),flush=True)
        return run.returncode
    global bpy, np, fit, measure
    import bpy
    import numpy as np
    sys.path[:0] = [str(HERE), str(HERE.parent/"fit"), str(ROOT/"Tools/K01HelmClayOptions")]
    import door_glass_clearance as fit
    import measure_r22 as measure
    if args.stage=="refit-review":
        result = binnacle_refit_review()
    elif args.stage=="r23-review":
        result = r23_review()
    elif args.stage=="contact-closeout":
        result = contact_closeout()
    else:
        result = audit(args.stage)
    OUT.mkdir(exist_ok=True)
    name = "clearance" if args.stage == "final" else "clearance-"+args.stage
    output = OUT/(name+".json")
    def scalar(x):
        if isinstance(x,np.generic):
            return x.item()
        raise TypeError(type(x).__name__)
    payload = json.dumps(result,ensure_ascii=False,indent=1,default=scalar)
    pending = OUT/(name+".pending.json")
    pending.write_text(payload,encoding="utf8")
    if output.exists():
        previous = read(output)
        fingerprint = previous.get("candidateGLB") or previous["modelSHA256"]
        if fingerprint != (result.get("candidateGLB") or result["modelSHA256"]):
            archive = OUT/(name+"-"+fingerprint[:12]+".json")
            if not archive.exists():
                output.rename(archive)
    pending.replace(output)
    print(output, flush=True)
    if args.stage in ("final","contact-closeout") and result["confirmedOrUnresolvedBlockers"]:
        raise ValueError(f"Final candidate blocked. See {output}")
    if args.stage=="refit-review" and not all(
            v["verifiedSevenCommonShapes"] and v["verifiedBrowEnds"] for v in result["variants"].values()):
        raise ValueError(f"Local refit failed. See {output}")
    return 0


if __name__ == "__main__":
    rc = main()
    if rc:
        raise SystemExit(rc)
