"""Check the reshaped cheek, its support on the rotating cap and its projected foot."""
from collections import Counter
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0,str(TOOLS/'K01RoofTurret841Scope/geometry'))
import fit as original
from measure import native_function

KEY = 'SM_K01Def_arm'
read = original.read
BASE = TOOLS/'K01RoofTurret842/model'
OUT = TOOLS.parent/'Automation/Evidence/K01RoofTurret842R1/geometry'


def triangles(folder,key):
    row = read(folder/'manifest.json')['parts'][key]
    path = folder/row['fbx']
    assert original.digest(path) == row['sha256']
    mesh = original.k1_fbx.batch_models(path,{key})[key]
    ix = original.k1_fbx.triangles(mesh)
    verts = mesh['V']*[100.,-100.,100.]
    tris = np.ascontiguousarray(verts[mesh['corners'][ix]])
    corners = np.column_stack((verts[mesh['corners']], mesh['N'], *mesh['UV'].values()))
    payload = corners[ix]
    materials = np.repeat(mesh['mat'],mesh['sizes']-2)
    return tris,Counter((p.tobytes(),int(m)) for p,m in zip(payload,materials,strict=True))


def project(q):
    p,y = np.radians([-25.217077,-43.208224])
    fw = np.array([np.cos(p)*np.cos(y),np.cos(p)*np.sin(y),np.sin(p)])
    right = np.array([-np.sin(y),np.cos(y),0.0])
    v = np.asarray(q) + [-300,0,403] - [-946,1151,1001]
    f = 960/np.tan(np.radians(47/2))
    return np.stack([890+f*(v@right)/(v@fw),280-f*(v@np.cross(fw,right))/(v@fw)],axis=-1)


def closed_shell(tris):
    # Check the actual FBX rather than the pre-triangulated outline. Each edge
    # must meet the exact same positions twice and have opposite winding.
    verts,indices=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    faces=indices.reshape(-1,3)
    edges=np.vstack([faces[:,(0,1)],faces[:,(1,2)],faces[:,(2,0)]])
    directed=Counter(tuple(edge) for edge in edges)
    assert all(count==1 and directed[b,a]==1 for (a,b),count in directed.items())
    # Positions are converted to the mirrored UE axes; triangle indices are
    # still ordered as in the FBX. Reverse once when evaluating signed volume.
    outward=tris[:,[0,2,1]]-verts.mean(0)
    volume=np.einsum('ij,ij->',outward[:,0],np.cross(outward[:,1],outward[:,2]))/6
    assert volume>0
    return dict(faces=len(faces),pairedEdges=len(edges)//2,
                openOrInconsistentlyOrientedEdges=0,signedVolumeCm3=round(float(volume),3))


def main():
    manifest = read(HERE/'manifest.json')
    tri, rows = triangles(HERE,KEY)
    old, oldrows = triangles(BASE,KEY)
    # New far cheek was appended after all retained faces in the exported FBX.
    start = manifest['retainedTriangles']
    identical = sum((rows & oldrows).values())
    assert identical >= start
    new = tri[start:]
    assert len(new) == manifest['newFarCheekTriangles']
    deck,_ = triangles(BASE,'SM_K01Def_yaw')
    topZ = deck[:,:,2].max()
    cap = np.unique(deck[np.isclose(deck[:,:,2],topZ)].round(4),axis=0)
    cap = cap[np.linalg.norm(cap[:,:2],axis=1)>20,:2]
    cap = cap[np.argsort(np.arctan2(cap[:,1],cap[:,0]))]
    footZ = new[:,:,2].min()
    sole = np.unique(new[np.isclose(new[:,:,2],footZ,atol=1e-4)][:,:2].round(4),axis=0)
    e = np.roll(cap,-1,axis=0)-cap
    # Cap is a convex chamfered octagon. Half-space signed distance applies
    # to the full sole since every edge and interior point lies in its hull.
    delta = sole[:,None,:]-cap[None,:,:]
    margin = ((e[None,:,0]*delta[:,:,1]-e[None,:,1]*delta[:,:,0])/np.linalg.norm(e,axis=1)).min()
    buried = topZ+382.5 - (footZ+403)
    assert .19 < buried < .21 and margin > 1., (buried,margin,sole.tolist())
    xy = (sole.max(0)+sole.min(0))/2
    shoe_uv = project(np.r_[xy,footZ])

    head,_ = triangles(BASE,'SM_K01Def_carrier')
    # Only the bearing journals intentionally meet the cheek's upper lug.
    shroud = head[np.abs(head[:,:,1]).max(1)<21.41]
    tube = original.turret()[0]['barrels']-[-300.,0.,473.]
    move = np.ascontiguousarray(np.concatenate([shroud,tube]))
    static = np.ascontiguousarray(new-[0,0,70])
    distance = native_function()
    angles = np.r_[-7.2,np.arange(-7.,76.,1.)]
    samples = []
    for angle in angles:
        c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        # Inverse UE pitch; express the fixed cheek in the moving frame.
        m = np.array([[c,0,s],[0,1,0],[-s,0,c]])
        samples.append(distance(np.ascontiguousarray(static@m.T),move)[0])
    # Continuous-pose bound using the smaller radius of the reversed cheek.
    radius = np.linalg.norm(static[:,:,[0,2]],axis=2).max()
    loss = 2*radius*np.sin(np.deg2rad(np.diff(angles).max())/4)
    lower = min(samples)-loss
    assert lower>0.5,(min(samples),loss)
    info = dict(armSHA256=manifest['parts'][KEY]['sha256'],units='centimetres',
                originalFaceCornerAttributesIncludingMaterialsUnchanged=identical,
                exportedFarCheek=closed_shell(new),
                soleEmbedCm=round(buried,4),soleMinimumCapEdgeMarginCm=round(margin,3),
                soleCentreArmLocalCm=np.r_[xy,footZ].round(3).tolist(),
                soleCentreRoofCropPx=shoe_uv.round(2).tolist(),
                farCheekToNonJournalHeadAndBarrels=dict(pitchRange=[-7.2,75.0],
                closestSampleAngle=float(angles[np.argmin(samples)]),closestSampleCm=round(min(samples),4),
                continuousLowerBoundCm=round(lower,4),maxNearestPoseDisplacementCm=round(loss,4)))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'far-foot-fit.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    print(json.dumps(info,indent=2))


if __name__=='__main__':
    main()
