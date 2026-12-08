"""Verify the geometry added to the R6 flight deck against K01 glazing, doors and live glass."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"fit"))
import door_glass_clearance as fit

native=Path(sys.argv[sys.argv.index("--")+1]).resolve()
prefix=sys.argv[sys.argv.index("--")+2] if len(sys.argv)>sys.argv.index("--")+2 else 'R7 |'
changed=None
if prefix=='--manifest':
    manifest=json.loads(Path(sys.argv[sys.argv.index('--manifest')+1]).read_bytes())
    changed={r['object'] for r in manifest['changes'] if r['action']!='remove'}
fit.NATIVE=native
manifest=json.loads((fit.SOURCE/"import-manifest.json").read_bytes())["parts"]
ids=set(fit.WINDSCREENS+sum(fit.DOORS.values(),[]))
parts=fit.native_triangles([r for r in manifest if r["id"] in ids])
windows={name:parts[name] for name in fit.WINDSCREENS}
doors={}
for sign,side in ((1,"positive"),(-1,"negative")):
    tris=np.concatenate([parts[k] for k in fit.DOORS[side]])
    doors[side]=fit.bounds(np.concatenate((tris+[0,sign*45.,0],tris+[0,sign*140.,0])))
added={}
heel_rims=[]
for row,tris in fit.candidate_triangles():
    if row['object'].startswith('Heel trough | pressed stainless perimeter'):
        heel_rims.append(fit.bounds(tris))
    if (row['object'] in changed if changed is not None else row["module"].startswith(prefix)):
        added[row["object"]]=tris
    elif row["module"].startswith("Screen "):
        windows[row["module"]]=tris
if len(windows)!=7 or not added or (changed is not None and set(added)!=changed):
    raise ValueError((list(windows),len(added)))
tested=added
if changed is not None:
    # A single retained mesh includes both pedal shafts and the two side racks.
    # Test the nonempty changed surface, not an enclosing box around all those original components.
    checked_base=json.loads((native/'detail-baseline.json').read_bytes())
    fit.NATIVE=Path(checked_base['directory'])
    if json.loads((fit.NATIVE/'cooked.json').read_bytes())['glbSHA256']!=checked_base['glb']:
        raise ValueError('Incorrect baseline for in-place contact verification')
    original={o['object']:t for o,t in fit.candidate_triangles() if o['object'] in changed}
    fit.NATIVE=native
    def keys(t):
        result=[]
        for triangle in t:
            v=tuple(tuple(p) for p in triangle)
            result.append(min(v,v[1:]+v[:1],v[2:]+v[:2]))
        return result
    tested={}
    geometry_unchanged=set()
    removal_only=set()
    for name,tris in added.items():
        previous=set(keys(original[name])) if name in original else set()
        new_keys=keys(tris)
        keep=[i for i,k in enumerate(new_keys) if k not in previous]
        if not keep and name in original and len(tris)==len(original[name]) and set(new_keys)==previous:
            geometry_unchanged.add(name)
        elif not keep and name in original and len(tris)<len(original[name]):
            removal_only.add(name)
        # A reversed triangle exposes its opposite side. A pure shading change
        # has no new coordinates, but still retains the existing physical fit.
        tested[name]=tris[keep] if keep else tris
protected={n:fit.tree(t) for n,t in windows.items()}
minimum={key:float("inf") for key in doors}
cuts=[]
for name,tris in tested.items():
    box=fit.bounds(tris)
    for label,bb in doors.items():
        minimum[label]=min(minimum[label],fit.box_distance(box,bb))
    for k,t in windows.items():
        if fit.box_distance(box,fit.bounds(t))>fit.EPS:
            continue
        for i,j in fit.tree(tris).overlap(protected[k]):
            if fit.intersection(tris[i],t[j]):
                cuts.append([name,k,i,j])
with (native/"K01-helm.glb").open("rb") as f:
    digest=hashlib.file_digest(f,"sha256").hexdigest()
evidence={"compiledSourceGLB":digest,"addedParts":sorted(added),"protected":list(windows),
          "closestDoorSweptBoundsCm":minimum,"intersections":cuts}
if changed is not None:
    entry=json.loads((fit.EVIDENCE/'entry-clearance.json').read_bytes())
    route=np.array(entry['approach'],float)
    radius=entry['realCapsule']['radius'];half=entry['realCapsule']['halfHeight']
    swept=np.array([route.min(0)-[radius,radius,0],route.max(0)+[radius,radius,2*half]])
    distances={k:fit.box_distance(fit.bounds(t),swept) for k,t in tested.items()}
    # Extend both actual foot-tray outlines up to 30 cm, including room for the toes.
    foot_boxes=[np.array([bb[0],bb[1]+[0,0,30]]) for bb in heel_rims]
    if len(foot_boxes)!=2:raise ValueError('Expected two native pressed heel-tray outlines')
    evidence['entryCapsuleBoundsClearanceCm']=min(distances.values())
    # A folded liner can cover a large area. Use each changed triangle's bounding
    # box to give conservative clearance at its actual location.
    def min_clear(tris,bb):
        lower,upper=tris.min(axis=1),tris.max(axis=1)
        gap=np.maximum(np.maximum(lower-bb[1],bb[0]-upper),0)
        return float(np.min(np.linalg.norm(gap,axis=1)))
    shoe_tested=tested
    if native.name in ('native-r18','native-r19','native-r20'):
        from heel_contact import SLIDES,check_slide
        # The two signed steel shoe-contact sheets already occupy this volume.
        # Verify their actual pressed upper surface against the old one. All
        # other changed objects still have to clear both shoe envelopes.
        contacts={}
        for name in SLIDES & tested.keys():
            own=min(foot_boxes,key=lambda b:fit.box_distance(fit.bounds(added[name]),b))
            contacts[name]=check_slide(original[name],added[name],own)
        evidence['heelContactSurfaces']=contacts
        # The retained combined rack includes a pedal shaft. When its draw
        # slots alone change, an exact equality of all installed native
        # triangles proves that its original pedal geometry was preserved.
        evidence['unchangedPhysicalTriangles']=sorted(geometry_unchanged)
        evidence['onlyRemovedPhysicalTriangles']=sorted(removal_only)
        shoe_tested={n:t for n,t in tested.items()
                     if n not in contacts and n not in geometry_unchanged and n not in removal_only}
    shoe_clear={n:min(min_clear(t,bb) for bb in foot_boxes) for n,t in shoe_tested.items()}
    evidence['footTrayAndShoeBoundsClearanceCm']=min(shoe_clear.values())
    evidence['changedSurfaceTriangles']={k:len(v) for k,v in tested.items()}
    if min(evidence['entryCapsuleBoundsClearanceCm'],evidence['footTrayAndShoeBoundsClearanceCm'])<=0:
        raise ValueError(f'Broadphase overlaps of original entry / shoe: {[n for n,d in distances.items() if d<=0]} / '
                         f'{[n for n,d in shoe_clear.items() if d<=0]}')
(native/"installed-fit.json").write_text(json.dumps(evidence,indent=2),encoding="utf8")
print(len(added),"installed parts",len(cuts),"surface intersections; door bounds separation cm",minimum)
if cuts or min(minimum.values())<=0:
    raise ValueError("Installed geometry reaches original glass or a door sweep")
