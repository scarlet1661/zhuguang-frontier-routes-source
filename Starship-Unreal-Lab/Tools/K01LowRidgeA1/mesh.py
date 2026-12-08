"""Form the A1 roof out of the MAIN828 hull in ship coordinates (+X forward, cm)."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / "Tools/Exterior748"))
from model import Surface, export_surface, norm, read_surface, source

KEY = "part_02484"
ASSET = "/Game/Wayfarer/Inspection577/K01Stern/Meshes/part_02484"
OUT = LAB / "Automation/Evidence/K01LowRidgeA1/model"
DONOR = LAB / "Automation/Evidence/K01FacetedShell828/stern-r1/fbx/part_02484.fbx"
DONOR_HASH = "3ce9d40f4b5a52cd87c9449dafc53cfb9015ada61079ba6c81ecc4722233f711"

# Each transverse section is mirrored about UE Y=0. At the cap the shallow
# trapezoid ends at the folded face above the original stern service panel.
# Pitches are gradual; each outside toe meets the retained shoulder at zero.
RAILS = [0, 54, 92, 126, 180, 225, 253, 275]
STATIONS = [
    # station x, width multiplier, vertical displacements across the half-roof
    (-1144.9, .65, [0,0,0,0,0,0,0,0]),
    (-1126, .78, [6,5,3,1,-2,-3,-1,0]),
    (-1072, .92, [13,12,10,7,2,-4,-3,0]),
    (-1040, .96, [5,4,3,2,1,-2,-1,0]),
    (-1012, 1., [0,0,0,0,0,0,0,0]),
    (-857, 1., [0,0,0,0,0,0,0,0]),
    (-804, 1., [17,15,12,9,3,-4,-3,0]),
    (-620, 1.07, [21,18,15,12,4,-4,-3,0]),
    (-437, 1.08, [20,17,15,12,4,-4,-3,0]),
    (-387, 1.06, [0,0,0,12,4,-4,-3,0]),
    (-213, 1.05, [0,0,0,12,4,-4,-3,0]),
    (-166, 1.04, [14,12,12,10,3,-4,-3,0]),
    (-111, 1.04, [0,0,13,10,3,-4,-3,0]),
    (410, 1.0, [0,0,13,10,3,-4,-3,0]),
    (465, .96, [15,13,11,8,2,-3,-2,0]),
    (532, .92, [10,9,7,5,1,-2,-1,0]),
    (607, .84, [4,3,2,1,0,-1,-.5,0]),
    (658, .77, [0,0,0,0,0,0,0,0]),
]


def halves(poly, distance):
    """Split one triangle/convex polygon, retaining all corner attributes."""
    d = np.array(distance)
    d[np.abs(d) < 1.e-7] = 0
    if np.min(d) >= 0:
        return poly, None
    if np.max(d) <= 0:
        return None, poly
    positive, negative = [], []
    for j, row in enumerate(poly):
        i = j-1
        if d[i]*d[j] < 0:
            p = poly[i] + d[i]/(d[i]-d[j])*(row-poly[i])
            positive.append(p)
            negative.append(p)
        if d[j] >= 0:
            positive.append(row)
        if d[j] <= 0:
            negative.append(row)
    return np.array(positive), np.array(negative)


def signed(poly, start, end):
    e = end-start
    return e[0]*(poly[:,1]-start[1])-e[1]*(poly[:,0]-start[0])


def make_stations():
    cells = []
    rails = np.array(RAILS)
    for (x, w, h), (x1, w1, h1) in zip(STATIONS, STATIONS[1:]):
        slab = []
        for sign in (-1, 1):
            a = np.column_stack([np.full(len(rails), x), rails*w*sign])
            b = np.column_stack([np.full(len(rails), x1), rails*w1*sign])
            for j in range(len(rails)-1):
                for verts, zs in [(np.array([a[j],b[j],b[j+1]]), [h[j],h1[j],h1[j+1]]),
                                   (np.array([a[j],b[j+1],a[j+1]]), [h[j],h1[j+1],h[j+1]])]:
                    if sign == -1:
                        verts=verts[::-1];zs=zs[::-1]
                    dz=np.linalg.solve(np.column_stack([verts,np.ones(3)]),zs)
                    slab.append((verts, dz, j))
        cells.append((x,x1,min(w,w1),max(w,w1),slab))
    return cells


def form(stock, hard_faces=False):
    result = Surface()
    stations = make_stations()
    touched, crown, min_d, max_d = 0, 0, 0., 0.
    for face, slot in zip(stock.faces, stock.slots):
        vs = face[:,:3]
        n = norm(np.cross(vs[1]-vs[0],vs[2]-vs[0]))
        if slot not in (1,2,3,4) or n[2] <= .04 or max(vs[:,2]) < 246:
            result.add(face,slot)
            continue
        clipped, untouched = [], []
        remainder = face
        remainder, back = halves(remainder,remainder[:,0]-STATIONS[0][0])
        if back is not None:
            untouched.append(back)
        for x,x1,minw,maxw,cells in stations:
            if remainder is None:
                break
            slab,remainder=halves(remainder,x1-remainder[:,0])
            if slab is None:
                continue
            # Clip the slab to its two tapered exterior boundaries first.
            wi=next(s[1] for s in STATIONS if s[0]==x)
            wj=next(s[1] for s in STATIONS if s[0]==x1)
            for side in (-1,1):
                if slab is None:
                    break
                limit=RAILS[-1]*(wi+(slab[:,0]-x)/(x1-x)*(wj-wi))
                slab,edge=halves(slab,limit-slab[:,1]*side)
                if edge is not None:
                    untouched.append(edge)
            if slab is None:
                continue
            boxlo,boxhi=slab[:,:2].min(0),slab[:,:2].max(0)
            for tri,dz,j in cells:
                if np.any(tri.min(0)>boxhi) or np.any(tri.max(0)<boxlo):
                    continue
                piece=slab
                for a,b in zip(tri,np.roll(tri,-1,axis=0)):
                    piece,_=halves(piece,signed(piece,a,b))
                    if piece is None:
                        break
                if piece is None:
                    continue
                p=piece.copy()
                shift=p[:,:2]@dz[:2]+dz[2]
                min_d=min(min_d,float(shift.min()));max_d=max(max_d,float(shift.max()))
                p[:,2]+=shift
                if hard_faces and np.max(np.abs(shift))>.02 and j<6:
                    # A pressed face has its actual geometric normal up to the
                    # bend; inherited smoothing would round off the shoulder.
                    folded=n.copy()
                    folded[:2]-=n[2]*dz[:2]
                    p[:,3:6]=norm(folded)
                else:
                    p[:,3:5]-=p[:,5,None]*dz[:2]
                    p[:,3:6]=norm(p[:,3:6])
                # The formed white roof uses the existing HullIvory section.
                # Its boundary is the actual low shoulder fold, not a stripe.
                newslot=1 if j<6 and slot in (1,2) else slot
                clipped.append((p,newslot))
                crown+=int(newslot!=slot)
        if remainder is not None:
            untouched.append(remainder)
        if not clipped:
            result.add(face,slot)
            continue
        touched+=1
        for p in untouched:
            result.add(p,slot)
        for p,s in clipped:
            result.add(p,s)
    return result,dict(sourceTopTrianglesTouched=touched,roofPiecesReassignedToIvory=crown,
                       verticalDeltaCm=[round(min_d,5),round(max_d,5)])


def main(hard_faces=False, finish=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert hashlib.sha256(DONOR.read_bytes()).hexdigest()==DONOR_HASH
    rows={p['id']:p for p in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
    pivot=np.array(rows[KEY]['origin'])
    mesh=source.batch_models(DONOR)[KEY]
    stock=read_surface(mesh,100,pivot)
    candidate,report=form(stock,hard_faces)
    if finish:
        candidate,details=finish(candidate)
        report.update(details)
    if hard_faces:
        survivors=Surface()
        for face,slot in zip(candidate.faces,candidate.slots):
            local=((face[:,:3]-pivot)*[.01,-.01,.01]).round(8).astype(np.float32).astype(float)
            # Quantize exactly as the Blender FBX exporter will before deciding
            # whether this boundary cut still represents a real triangle.
            edges=local-np.roll(local,1,axis=0)
            if np.linalg.norm(edges,axis=1).min()>1e-6 and np.linalg.norm(np.cross(edges[0],edges[1]))>1.e-9:
                survivors.faces.append(face)
                survivors.slots.append(slot)
        report['subMicronOrCollapsedCutsRemoved']=len(candidate.faces)-len(survivors.faces)
        candidate=survivors
    dest=OUT/'fbx'/(KEY+'.fbx')
    dest.parent.mkdir(parents=True,exist_ok=True)
    metadata=export_surface(KEY,candidate,pivot,mesh['slots'],list(mesh['UV']),dest)
    exported=source.batch_models(dest)[KEY]
    assert exported['slots']==mesh['slots'] and list(exported['UV'])==list(mesh['UV'])
    assert len(exported['sizes'])==len(candidate.faces)
    metadata.update(asset=ASSET,pivot=pivot.tolist(),fbx='fbx/'+dest.name)
    (OUT/'geometry.json').write_text(json.dumps(dict(parts={KEY:metadata},sourceSha256=DONOR_HASH,
        sourceTriangles=len(stock.faces),shipSpace='UE centimetres; symmetric about Y=0',sectionOffsets=RAILS,
        stations=STATIONS,**report),indent=2),encoding='utf8')
    print(metadata,report)

if __name__=='__main__':
    main()
