"""Prepare the existing stage-three gap with fixed sources, bounds and cameras."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
E = L / 'Automation/Evidence/Surface577'
A = L.parent / 'Starship-Interior/artifacts/gameplay-art'
sys.path.insert(0, str(L / 'Tools/Rock568'))
import mesh_delta as fbx

read = lambda p: json.loads(p.read_bytes())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ref = lambda p: dict(path=str(p), sha256=sha(p))


def write(p, value):
    assert not p.exists(), p
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode())


rock = A / 'ART-WORLD-14-belt-environment-v1/candidate-foundation-p0'
mesh = rock / 'fbx/SM_W14_MotherRock.fbx'
assert sha(mesh) == '4ddf9133f6f76f7835e820ba371a47283d08b53734d5a83412895f7a47ab736b'
t = fbx.arrays(fbx.k.read(mesh))['triangles'][:, :, [1, 0, 2]]
v0, e1, e2 = t[:, 0], t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]
den = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
samples = []
for side in (-1, 1):
    for x in np.linspace(-6500, 6500, 27):
        for y0 in (4700, 5300, 5900):
            y = side*y0
            dx, dy = x-v0[:, 0], y-v0[:, 1]
            u = np.divide(dx*e2[:, 1]-dy*e2[:, 0], den, out=np.zeros_like(den), where=np.abs(den)>1e-8)
            v = np.divide(e1[:, 0]*dy-e1[:, 1]*dx, den, out=np.zeros_like(den), where=np.abs(den)>1e-8)
            valid = (np.abs(den)>1e-8)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)
            z = v0[:, 2]+u*e1[:, 2]+v*e2[:, 2]
            valid &= z < -215
            assert valid.any(), (x, y)
            top = float(z[valid].max())
            assert -645 <= top <= -215, (x, y, top)
            samples.append(dict(x=float(x), y=float(y), rockZ=top, padBottomZ=-215, gapCm=-215-top))
write(E / 'pad-stage-ground-samples.json', dict(source=ref(mesh), samples=samples,
      limitation='Finite vertical source-triangle samples only; not continuous seating or candidate intersection acceptance. Candidate must fit the actual triangle surface.'))

sources = [mesh, rock/'assembly.json', rock/'joints.json',
           L/'Content/World428/Data/assembly.json', L/'Content/World428/Data/environment571.json',
           L/'Automation/Evidence/Environment571/protection.json',
           L/'Automation/Evidence/Foundation574/runtime-pad.json', E/'views.json',
           E/'pad-stage-ground-samples.json', E/'pad-support-visibility.json',
           E/'originals-equipment-for-claude.json',
           L/'Content/World428/Finish563/MI_W11_MineFrame.uasset']
contract = dict(task='MAIN577-stage3', parentGoal='MAIN577', status='author-ready',
    target='Close the real central berth pad-to-rock gap with two coherent low side bases, readable at a normal approach distance.',
    sources=[ref(p) for p in sources],
    output=dict(root=str(A/'ART-WORLD-14-belt-environment-v1'), source='source-pad-supports-p0', candidate='candidate-pad-supports-p0'),
    frame='Site-local UE centimetres; use the frozen foundation assembly export transform once. Include three axis witnesses per mesh.',
    main=dict(
        allowedVolumesCm=[dict(min=[-6500,-5900,-650],max=[6500,-4700,-215]),dict(min=[-6500,4700,-650],max=[6500,5900,-215])],
        design='Two low coherent foundations under the pad sides, with a continuous top bearing edge and grounded feet/base. Avoid a forest of tiny posts or screws. Open structural recesses are allowed inside this envelope. Do not draw a solid cover in front of an unclosed gap.',
        contacts='Top bearing at pad underside Z=-215, with at most 0.1 cm intentional inward contact to avoid a gap. Bottom follows the existing mother-rock triangles; deliberate 1-5 cm burial only at listed foot/base contacts. Record each intentional pair and points. No unrelated intersections.',
        materials=[dict(slot='MI_W11_MineFrame',asset='/Game/World428/Finish563/MI_W11_MineFrame')],
        budget=dict(meshesMax=2,instancesMax=2,trianglesTotalMax=2000,newTextures=0,newMaterials=0,newLights=0),
        collision='Visual-only initial proposal, no new collision. Existing pad UBox and existing rock/equipment query remain. NoCollision does not waive geometric clearance.',
        protection=['No changes to ship silhouette, pad top, gameplay, navigation, mechanisms, cargo paths, source rock, other scene rows, existing query or user saves.',
                    'Approach box X+-50000/Y+-4500/Z[-500,3500] and pad protected box remain fully clear. No material may cross Y=+-4500 above Z=-500.',
                    'Keep normal camera, solar direction, exposure and existing materials. Do not recover the rejected surface-p1/p2 rock or MAIN572 floating trusses.',
                    'The source envelope is a design allowance, not an engineering load/stress certification.']),
    reuse=dict(rock='/Game/World428/Foundation574/Meshes/SM_W14_MotherRock',
               oldConnectors='MAIN572 pieces do not directly fit these short low supports; reference only, no blind reuse.'),
    cameras=dict(source=str(E/'views.json'),required='Existing MAIN576 near-exterior normal +X approach, full scene, 720p before/after, with current MAIN577 equipment. Retain complete site transform and camera basis.',
                 conditional='Only add the existing berth-wide view if any changed geometry is actually visible; current short-support samples are entirely pad-occluded there. Do not render it solely to reach a count.',
                 limitation='Preflight small 1.5m posts project about 3-4px wide and 7-8px tall near approach; these finite samples do not establish visible benefit for a new base. Check full-scene occlusion first.'),
    backup=dict(target='Read-only scale anchors around the same berth: existing loading gantry belt_mine/000 and ore storage belt_mine/004.',
                scope='Use current assembly/source meshes and existing ordinary images to identify at most two visible access/guardrail/cargo-scale discontinuities. Do not invent an accessible doorway or claim a mismatch from industrial equipment size alone.',
                delivery='One source/SHA/dimension/view table; one annotated engineering diagram from an existing image if a real issue is found. No new geometry, texture or render.',
                stop='No normal-view problem or no valid human/cargo reference: record none and stop. Do not remodel accepted structures.'),
    delivery=['Editable source, at most two FBX meshes, assembly/slot/axis witnesses and rollback (remove added rows).',
              'Exact new-geometry checks against original approach/pad volumes and current nearby meshes; explicit intended rock/base contacts.',
              'One normal 720p pair. CPU previews labelled CPU; record no-benefit stop if support still cannot be read at normal size.'],
    acceptance=['Ordinary 720p/1080p same camera/exposure shows a grounded pad edge rather than a floating sheet. Mere polygon additions are insufficient.',
                'Original collision, approach, cargo movement and ordinary arrival retained; native import and only changed-risk tests by engineering.',
                'Current source data matches frozen reference SHA; no earlier rejected art is installed as part of this batch.'],
    limits=dict(attemptsMax=2,noLongClips=True,noFrozenEdits=True,noPersonalSaveAccess=True,noUnityChanges=True),
    installed=False,unrealVerified=False,gpuVerified=False)
path=L/'Docs/ArtContracts/ART-WORLD-14-pad-supports-main577.json'
write(path,contract)
print(json.dumps(dict(contract=str(path),sha256=sha(path),groundSamples=len(samples),gapRangeCm=[min(x['gapCm'] for x in samples),max(x['gapCm'] for x in samples)])))
