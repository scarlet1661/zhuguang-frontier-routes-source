# MAIN690 package (Claude): candidate-gear-service-lamp-p0.building from the work dir (README written separately is kept), binding, SHA256SUMS.
# Usage: python e1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'tr\SM_W08_GearServiceLamp.fbx', r'fbx\SM_W08_GearServiceLamp.fbx'); cp(r'tr\GearServiceLamp_source.blend', r'source\GearServiceLamp_source.blend')
cp(r'cmp\gear-stock_before_720.png', r'views\gear-stock_before_720.png'); cp(r'cmp\gear-stock_after_720.png', r'views\gear-stock_after_720.png'); cp('review-sheet.png', r'views\review-sheet.png')
for a, b in ((r'tr\trial.json', 'trial.json'), (r'cmp\composite.json', 'composite.json')): cp(a, 'data\\' + b)
for f in ('b1_lamp_bl.py', 'c1_composite.py', 'd1_sheet.py', 'e1_package.py', 'k1_fbx.py'): cp(f, 'source\\' + f)
T = json.load(open(os.path.join(WK, 'tr', 'trial.json')))
B = {'scope': 'haven FreightHangar, K-01 near-side front gear; isolated review only (MAIN690)',
     'reuseSearch': 'no installed floor lamp, lamp stand or tool rack: SourceData manifests (RuntimeWorld / ship / RuntimeCargo / RuntimeCabin) and delivered art FBX searched; only mast beacons, gantry beacon head, 8.6 m ceiling fixtures and lamp-colour materials exist',
     'newVisual': {'fbx': 'fbx/SM_W08_GearServiceLamp.fbx', 'sha256': sha(os.path.join(PK, 'fbx', 'SM_W08_GearServiceLamp.fbx')), 'triangles': T['triangles'], 'asset': 'private, e.g. /Game/Wayfarer/Hangar690/Meshes/SM_W08_GearServiceLamp',
                   'locationWorldCm': [700.0, 750.0, -163.0], 'rotation': [0, 0, 0], 'scale': 1.0, 'parent': 'FreightHangar root wpart_00280 (identity)',
                   'frame': 'UE cm = FBX file coords x (100, -100, 100) + location; UnitScaleFactor 1, Lcl Scaling 100, Lcl Rotation (0, 0, 180); local extents (-47, -41, 0)..(28.9, 45.6, 112.4)', 'collision': 'NoCollision (display only)'},
     'slots': [{'index': 0, 'name': 'wmat_0011', 'use': 'tripod legs, mast, visor, handle'}, {'index': 1, 'name': 'wmat_0009', 'use': 'feet, hub, yoke, housing, fins'}, {'index': 2, 'name': 'wmat_0008', 'use': 'lens / emitting face (listed separately; haven lamp-face material)'}],
     'headWitness': {'emitterCentreUeCm': [700.0, 750.0, -73.0], 'axis': [-0.3576, -0.9327, -0.0468], 'lensSizeCm': [31, 21], 'lensPlane': 'normal = axis, centre 0.2 cm behind the emitter point', 'pixel720': T['headPx'], 'basePixel720': T['basePx'],
                     'suggestedSpot': 'engineering decides: outer half-angle >= 13.3 deg covers the gear casing / shoe top (MAIN687)'},
     'envelopeWorldCm': T['envelopeWorldCm'], 'selfShadow': T['selfShadow'], 'clearance': {'toK01PlanM': round(T['clearance']['toK01PlanCm'] / 100, 2), 'toBoardingWalkZoneM': round(T['clearance']['toWalkZoneXCm'] / 100, 2), 'walkZoneXY': T['clearance']['walkZoneXY']},
     'unchanged': ['hangar floor, lights, exposure', 'K-01, boarding platform and stairs', 'shore-power reel candidate'],
     'rollback': 'remove the private lamp actor / row (and the engineering spot light if added); nothing installed is modified'}
json.dump(B, open(os.path.join(PK, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')), 'fbx', sha(os.path.join(PK, 'fbx', 'SM_W08_GearServiceLamp.fbx'))[:8])
