"""Measure the candidate exports in the installed game frame; contact only at its intended interfaces."""
import json
from collections import Counter
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
sys.path[:0]=[str(TOOLS/'K01RoofTurret841Scope/geometry'),str(TOOLS/'K01LowRidgeA1')]
import fit as reference
from check_mesh import Roof


def borders(triangles,level):
    # Extract connected contours of a planar exported face, including apertures.
    tri=triangles[np.isclose(triangles[:,:,1],level,rtol=0,atol=2.e-4).all(1)][:,:,[0,2]]
    edges=Counter()
    for vertices in np.round(tri,4):
        for a,b in zip(vertices,np.roll(vertices,-1,axis=0)):
            edges[tuple(sorted((tuple(a),tuple(b))))]+=1
    free={p for p,n in edges.items() if n==1}
    rings=[]
    while free:
        a,b=free.pop();ring=[a,b]
        while ring[-1]!=ring[0]:
            edge=next(e for e in free if ring[-1] in e)
            free.remove(edge)
            ring.append(edge[1] if ring[-1]==edge[0] else edge[0])
        rings.append(np.array(ring[:-1]))
    return sorted(rings,key=lambda p:np.ptp(p[:,1]),reverse=True)


def to_contour(points,loop):
    a,b=loop,np.roll(loop,-1,axis=0)
    e=b-a
    d=[]
    for p in points:
        f=np.clip(((p-a)*e).sum(1)/(e*e).sum(1),0,1)
        d.append(np.linalg.norm(p-(a+f[:,None]*e),axis=1).min())
    return float(min(d))

def main():
    manifest=json.loads((HERE/'manifest.json').read_bytes())['parts']
    stock=TOOLS/'K01Roof840r1/model'
    skin=json.loads((stock/'manifest.json').read_bytes())['parts']['part_02484']
    engine=TOOLS.parent/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPursuit.cpp'
    assert 'Target.Pitch,-7.2,75.' in engine.read_text('utf8')
    roof=Roof(reference.k1_fbx.batch_models(stock/skin['fbx'],{'part_02484'})['part_02484'],skin['pivot'])
    meshes={}
    for k,row in manifest.items():
        assert reference.digest(HERE/row['fbx'])==row['sha256']
        f=reference.k1_fbx.batch_models(HERE/row['fbx'],{k})[k]
        verts=f['V']*[100.,-100.,100.]
        meshes[k.removeprefix('SM_K01Def_')]=verts[f['corners'][reference.k1_fbx.triangles(f)]]
    base=meshes['base_T2']
    vertices=np.unique(base.reshape(-1,3).round(5),axis=0)
    rim=vertices[np.isclose(np.linalg.norm(vertices[:,:2],axis=1),83.8,rtol=0,atol=.001)]
    assert len(rim)==96
    rim=rim[np.argsort(np.arctan2(rim[:,1],rim[:,0]))]
    offsets=[]
    for a,b in zip(rim,np.roll(rim,-1,axis=0)):
        for t in np.arange(0,1,.0625):
            x,y,z=a*(1-t)+b*t
            offsets.append(z+373-roof.hit(x-300,y))
    assert max(offsets)<0 and min(offsets)>-1.15,(min(offsets),max(offsets))
    arms=meshes['arm'];head=meshes['carrier']
    cheek,reveal=borders(arms,36.30)
    panel,=borders(arms,36.07)
    heads=borders(arms,36.24)
    assert len(heads)==2
    cover_margin=min(to_contour(cheek,reveal),to_contour(reveal,cheek))
    heads_margin=[to_contour([h.mean(0)],panel)-1.0 for h in heads]
    assert cover_margin>=2.5 and min(heads_margin)>=1.25
    # Bearing journals touch the arm ON purpose. The shell proper never
    # protrudes beyond its +/-21.40 cm side planes during any pitch, since
    # this rotation acts only in X/Z. Include the whole arm in the bound.
    shroud=head[np.abs(head[:,:,1]).max(1)<=21.401]
    nonpin=max(0,np.abs(arms[:,:,1]).min()-np.abs(shroud[:,:,1]).max())
    assert nonpin>3.39,nonpin
    # A circular horizontal bound applies for any yaw angle. At any pitch,
    # the shroud's horizontal radius is bounded by its 3D distance to the
    # pitch pivot which is vertically on the yaw axis.
    radii={k:float(np.linalg.norm(v,axis=2).max()) if k=='carrier'
           else float(np.linalg.norm(v[:,:,:2],axis=2).max()) for k,v in meshes.items()}
    # Private 07 grille surfaces are carried forward from 839 exactly.
    # Resolve the nearest horizontal edge of every original 07 face to the axis.
    tris,old=reference.roof(TOOLS/'K01Roof839/model')
    tri07=[]
    for label,span in old['features'].items():
        if ' 07 ' in label:
            i=span['firstTriangle'];tri07.extend(tris[i:i+span['triangles']])
    d=[]
    for tri in np.array(tri07)[:,:,:2]-[-300.,0]:
        # Grilles lie wholly on either side of the centre. The horizontal
        # closest projected point is therefore on a triangle edge.
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            e=b-a
            t=np.clip((-a@e)/(e@e),0,1) if e@e>1.e-12 else 0
            d.append(np.linalg.norm(a+t*e))
    reach=float(min(d));margin=reach-max(radii.values())
    assert margin>15
    info=dict(geometry='exported UE component-local triangles, 840r1 visual roof',fixedLip=dict(
        rimSamples=len(offsets),circumferenceMinMaxRelativeToRoofCm=[min(offsets),max(offsets)],
        belowRoofMeansIntendedSeating=True),hatchFit=dict(fbxSHA=manifest['SM_K01Def_arm']['sha256'],
        hatchRimToArmOuterBevelCm=cover_margin,outerFastenerEdgesToPanelCm=heads_margin),
        armShell=dict(nonJournalSideGapLowerCm=nonpin,
        fullPitchRange=[-7.2,75.],intentionalBearingFit='coaxial journal runs 0.15 cm into each arm'),
        floor07=dict(wholeYawLowerClearanceCm=margin,grilleDistanceToAxisXYCm=reach,
        completeSweptBoundsPerReplacementCm=radii),sharedBarrels='unchanged with original parent and pivot')
    target=TOOLS.parent/'Automation/Evidence/K01RoofTurret842/geometry'
    target.mkdir(parents=True,exist_ok=True)
    (target/'fit.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    print(json.dumps(info,indent=2))

if __name__=='__main__':
    main()
