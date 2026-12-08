"""Locate the K-01 bunk ceiling from the photographed pillow view and make its optical slide."""
import hashlib
import importlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01BeddingStudy/shelf-and-ceiling-a"
REFERENCE = OUT.parent / "berth-shelf-and-overhead-concepts/reference"
WITNESSES = [(610, 250), (480, 145), (782, 145), (775, 365), (485, 360), (640, 322)]


def unit(vec):
    return vec / np.linalg.norm(vec)


def intersections(origin, directions, triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    e1, e2 = b - a, c - a
    offset = origin - a
    q = np.cross(offset, e1)
    normal = np.cross(e1, e2)
    result = []
    for ray in directions:
        cross = np.cross(ray, e2)
        det = (e1 * cross).sum(axis=1)
        inv = np.divide(1., det, out=np.zeros_like(det), where=np.abs(det) > 1e-8)
        u, v, t = (offset * cross).sum(1)*inv, (q @ ray)*inv, (q*e2).sum(1)*inv
        hit = np.flatnonzero((inv != 0) & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > .025))
        if hit.size:
            i = hit[np.argmin(t[hit])]
            n = unit(normal[i])
            result.append((float(t[i]), origin+ray*t[i], n if n@ray < 0 else -n))
        else:
            result.append(None)
    return result


def load_nearby(rows):
    addon = next(Path("C:/Program Files/Blender Foundation/Blender 5.2").glob("*/scripts/addons_core/io_scene_fbx/fbx2json.py"))
    sys.path.insert(0, str(addon.parent))
    import fbx2json
    parts = {}
    for batch in sorted({r["fbx"] for r in rows.values()}):
        doc, _ = importlib.reload(fbx2json).parse(str(LAB/"SourceData/FBX"/batch), use_namedtuple=True)
        objects = next(e for e in doc.elems if e.id == b"Objects")
        for obj in objects.elems:
            if obj.id != b"Geometry":
                continue
            name = obj.props[1].split(b"\0")[0].decode()
            if name not in rows:
                continue
            props = {e.id:e.props[0] for e in obj.elems if e.id in (b"Vertices", b"PolygonVertexIndex")}
            vertices = np.asarray(props[b"Vertices"]).reshape(-1,3)*[100,-100,100]+rows[name]["origin"]
            flat = np.asarray(props[b"PolygonVertexIndex"])
            ends = np.flatnonzero(flat < 0)
            if (np.diff(np.r_[-1, ends]) == 3).all():
                ids = np.where(flat<0,-flat-1,flat).reshape(-1,3)
            else:
                ids = []
                start = 0
                for end in ends:
                    face = flat[start:end+1].copy()
                    face[-1] = -1-face[-1]
                    ids.extend((face[0],face[j],face[j+1]) for j in range(1,len(face)-1))
                    start = end+1
            parts[name] = vertices[np.asarray(ids)]
    return parts


def optical_layout():
    manifest = json.loads((LAB/"SourceData/import-manifest.json").read_bytes())
    rows = {r["id"]:r for r in manifest["parts"] if np.all(np.asarray(r["boundsMax"]) >= [120,-320,100])
            and np.all(np.asarray(r["boundsMin"]) <= [420,-145,325])}
    scene = load_nearby(rows)
    capture = json.loads((REFERENCE/"shipping/720/captures.json").read_bytes())
    assert capture["images"]["pillow-up.png"] == hashlib.sha256((REFERENCE/"shipping/720/pillow-up.png").read_bytes()).hexdigest()
    row = next(s for s in capture["samples"] if s["file"]=="pillow-up.png")
    import re
    def vector(text):
        return np.asarray([float(v) for v in re.findall(r"[XYZ]=\s*(-?[\d.]+)",text)])
    eye = vector(row["cameraLocal"])
    forward = unit(vector(row["targetLocal"])-eye)
    right = unit(np.cross((0,0,1),forward))
    up = unit(np.cross(forward,right))
    focal = 640/np.tan(np.deg2rad(row["fov"]/2))
    rays = [unit(forward+(x+.5-640)/focal*right-(y+.5-360)/focal*up) for x,y in WITNESSES]
    def first(origin,rays):
        best=[None]*len(rays)
        for name,triangles in scene.items():
            for i,hit in enumerate(intersections(origin,rays,triangles)):
                if hit and (best[i] is None or hit[0]<best[i][0]):
                    best[i]=(hit[0],name,hit[1],hit[2])
        return best
    view_hits=first(eye,rays)
    assert all(view_hits),view_hits
    _,receiver,centre,normal=view_hits[0]
    print("View hits",[(pt,h[1],h[2].round(2).tolist()) for pt,h in zip(WITNESSES,view_hits)],flush=True)
    xdir=unit(right-normal*np.dot(right,normal))
    ydir=unit(np.cross(normal,xdir))
    if ydir@up>0: ydir=-ydir
    # The lens sits above the original bedside terminal, within its footprint.
    lens=np.array([228.,-184.7,194.7])
    span=[76.,58.]
    ends=[centre,*(centre+x*xdir*span[0]+y*ydir*span[1] for x,y in
                   ((-.42,-.36),(.42,-.36),(.42,.36),(-.42,.36)))]
    beam=first(lens,[unit(t-lens) for t in ends])
    assert all(h and h[1]==receiver and np.linalg.norm(h[2]-t)<.1 for h,t in zip(beam,ends)),[(h[1],h[2]) if h else None for h in beam]
    v=lambda a:np.asarray(a).round(6).tolist()
    rr=rows[receiver]
    return dict(receiver=receiver,asset="/Game/Wayfarer/Meshes/"+Path(rr["fbx"]).stem+"_"+receiver,
                slot=rr["slots"][0],pivot=rr["origin"],centre=v(centre),normal=v(normal),axisU=v(xdir),axisV=v(ydir),
                lens=v(lens),span=span,camera=reference_camera(row),viewHits=[dict(pixel=p,part=h[1],at=v(h[2])) for p,h in zip(WITNESSES,view_hits)],
                opticalHits=[v(h[2]) for h in beam])


def reference_camera(row):
    return {k:row[k] for k in ("file","cameraLocal","targetLocal","fov")}


def make_slide():
    # Three linear optical masks: cool arc, ivory/cool stars, amber locator.
    w,h=1024,768
    yy,xx=np.mgrid[:h,:w]
    stars=np.zeros((h,w))
    locations=[(.14,.34,3.7),(.20,.68,2.2),(.24,.50,2.8),(.30,.25,3.3),(.34,.76,1.8),
               (.37,.43,4.8),(.44,.18,1.9),(.46,.60,2.5),(.53,.32,2.5),(.61,.67,3.8),
               (.67,.23,2.2),(.70,.43,3.5),(.77,.55,2.0),(.84,.32,2.8),(.82,.73,1.8)]
    for x,y,r in locations:
        dist=(xx-x*w)**2+(yy-y*h)**2
        stars=np.maximum(stars,np.exp(-dist/(2*r*r))+.085*np.exp(-dist/(11*r*r)))
    arcs=Image.new("L",(w,h))
    draw=ImageDraw.Draw(arcs)
    def arc(p,q,r):
        vals=[]
        for t in np.linspace(0,1,151):
            v=(1-t)**2*np.asarray(p)+2*t*(1-t)*np.asarray(q)+t*t*np.asarray(r)
            vals.append(tuple((v*np.array([w,h])).tolist()))
        draw.line(vals,fill=197,width=3)
    arc((.14,.34),(.20,.405),(.37,.43))
    arc((.37,.43),(.535,.467),(.61,.67))
    ring_dist=np.hypot(xx-.37*w,yy-.43*h)
    ring=np.exp(-((ring_dist-13.0)**2)/(2*1.8**2))
    data=np.dstack((np.asarray(arcs.filter(ImageFilter.GaussianBlur(.85))),
                    np.uint8(np.clip(stars*255,0,255)),np.uint8(ring*232)))
    # Use a power-of-two slide so the working mip chain is available at oblique angles.
    Image.fromarray(data).resize((1024,1024),Image.Resampling.LANCZOS).save(OUT/"T_K01_BerthStarSlide.png")


if __name__=="__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    layout=optical_layout()
    make_slide()
    (OUT/"optics.json").write_text(json.dumps(layout,indent=2),encoding="utf-8")
    print(layout["receiver"],layout["centre"],layout["normal"])
