# assemble the data files of candidate-mother-rock-lintel-p2 (721W3) from the build outputs (no new measurement here).
# Usage: python r33_pkgdata.py <rock3 dir> <package .building dir>
import sys, os, json, shutil
R, B = sys.argv[1], sys.argv[2]; D = os.path.join(B, 'data')
mc = json.load(open(os.path.join(R, 'q12_checks.json'), encoding='utf-8'))
mc['volumeM3'] = {'method': 'absolute enclosed volume of each final FBX read the same way (raw cm [y, x, z] / 100 = site m), |signed tetra sum| (source/r21_volume.py)',
                  'installed660': 116208852.8, 'frozen721W': 111597860.3, 'ridgeFix721W2': 110614956.8, 'candidate721W3': 111346766.1,
                  'deltaVsInstalled660': -4862086.7, 'deltaVsInstalled660Percent': -4.18, 'deltaVsFrozen721W': -251094.2, 'deltaVsFrozen721WPercent': -0.22,
                  'deltaVs721W2': 731809.3}
mc['minAreaNote'] = 'w13 rounds to 0.01 cm2; m5_fbx minCross2 4.35e-6 cm4 is above the UE drop threshold 1e-8, ueDegenerate 0'
json.dump(mc, open(os.path.join(D, 'model-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cd = json.load(open(os.path.join(R, 'q12_collision_vs721W.json'), encoding='utf-8')); cd['frozen721W'] = cd.pop('base721'); cd['new721W3'] = cd.pop('new')
cd['note'] = 'same method as candidate-mother-rock-whole-p0/data/collision-difference.json; reference display = frozen 721W (42f13385, the isolated import), candidate = 721W3'
json.dump(cd, open(os.path.join(D, 'collision-difference.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for a, b in (('q12.json', 'design-params.json'), ('q12_bearings.json', 'berth-supports.json'), ('q12_routegaps.json', 'route-gaps.json'), ('q12_airsplit.txt', 'cavity-guard.txt'), ('q12_roof.txt', 'tunnel-roof-check.txt')):
    shutil.copy(os.path.join(R, a), os.path.join(D, b))
shutil.copy(os.path.join(R, 'fbx12', 'fbx', 'SM_MineRock_Foreground721W3-report.json'), os.path.join(D, 'fbx-report.json')); shutil.copy(os.path.join(R, 'fbx12', 'coplanar-check.json'), os.path.join(D, 'coplanar-check.json'))
print('ok')
