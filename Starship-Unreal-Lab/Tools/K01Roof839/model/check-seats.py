"""Check actual mounting rims, shoulder contacts and rail access on the exported hull."""
import json
from pathlib import Path
import sys

from mathutils import Vector
from mathutils.geometry import intersect_ray_tri
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Roof839.fixtures import tree, triangles
from K01Nozzle832.model import build as io


def part(folder, key):
    row = json.loads((folder/'manifest.json').read_bytes())['parts'][key]
    raw = io.source.batch_models(folder/row['fbx'], {key})[key]
    return triangles(raw, io.ORIGINS[key])


def crossing_points(a, b):
    points=[]
    for edges, target in ((a,b),(b,a)):
        corners=[Vector(p) for p in target]
        for p,q in zip(edges,np.roll(edges,-1,axis=0)):
            p,q=Vector(p),Vector(q)
            delta=q-p
            if delta.length<1.e-4:continue
            pt=intersect_ray_tri(*corners,delta.normalized(),p,True)
            if pt is not None and (pt-p).length<=delta.length+.005:
                points.append(list(pt))
    return points


def main():
    key = 'part_02484'
    faces = part(HERE, key)
    report = json.loads((HERE/'geometry.json').read_bytes())
    roof = tree(faces[:report['retainedTriangles']])
    shoulder_faces = {k:part(TOOLS/'K01Service838/model', k) for k in ('part_02487','part_02488')}
    shoulders = {k:tree(faces) for k,faces in shoulder_faces.items()}
    spans = report['features']
    down = Vector((0,0,-1))
    up = Vector((0,0,1))
    summary = {}
    for name, r in spans.items():
        start = r['firstTriangle']
        zone = faces[start:start+r['triangles']]
        zone_tree = tree(zone)
        pairs = {k:len(zone_tree.overlap(other)) for k,other in shoulders.items()}
        row = dict(shoulderTriangleCrossings=pairs)
        if 'mounting plinth' in name or 'continuous seat' in name:
            # Every second facet in the first ring of the FBX belongs to its
            # lower contact perimeter. Reconstruct its vertex order from the
            # export, rather than assuming handedness of polygon indices.
            is_vent = 'continuous seat' in name
            if is_vent:
                divisions=(14,1,12,1,14,1,12,1)
                n=sum(divisions)
                bands=['buried foot','inclined outer skirt','outer lip roll','outer rim roll',
                       'bright face','well seal roll','well lip return','recessed wall','well bottom']
                contacts_by_band={}
                lip_points=[]
                for key,other in shoulders.items():
                    for own, other_idx in zone_tree.overlap(other):
                        label=bands[min(own//(2*n),len(bands)-1)]
                        contacts_by_band.setdefault(label,set()).add(own)
                        if label in ('bright face','well seal roll'):
                            lip_points+=crossing_points(zone[own],shoulder_faces[key][other_idx])
                row['touched07TrianglesByBand']={label:len(indices) for label,indices in contacts_by_band.items()}
                if lip_points:
                    p=np.array(lip_points)
                    row['lipJointBoundsShipCm']=[p.min(0).round(2).tolist(),p.max(0).round(2).tolist()]
            else:
                # The first six strips have a common number of perimeter edges.
                n=r['triangles']//12
            verts=zone[:2*n].reshape(-1,3)
            points=np.unique(verts.round(4),axis=0)
            contacts=[]
            for x,y,z in points:
                hit=roof.ray_cast(Vector((x,y,z+6)),down,19.)[0]
                if hit is not None:
                    contacts.append(float(z-hit.z))
            row['hemDeckProjection']=dict(checkedRimVertices=len(points),deckHits=len(contacts),
                    lowestCm=round(min(contacts),3), highestCm=round(max(contacts),3),
                    buriedVertices=sum(d<0 for d in contacts))
        summary[name]=row
    # Direct overhead sight line in the central rail footprint, using the full
    # new skirt/crown/louvre geometry. Both ends and both long edges included.
    new_tree=tree(faces[report['retainedTriangles']:])
    rail_points=[(x,y) for x in np.linspace(-100,400,101) for y in np.linspace(-45,45,19)]
    blocked=[(float(x),float(y)) for x,y in rail_points if
             new_tree.ray_cast(Vector((x,y,313)),up)[0] is not None]
    result=dict(fbxSHA256=report['fbxSHA256'],roofRimsAndShoulders=summary,
                railOverhead=dict(boundsShipCm=[[-100,-45,313],[400,45,313]],
                                  samples=len(rail_points),obstructions=blocked))
    (HERE/'seat-check.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__':
    main()
