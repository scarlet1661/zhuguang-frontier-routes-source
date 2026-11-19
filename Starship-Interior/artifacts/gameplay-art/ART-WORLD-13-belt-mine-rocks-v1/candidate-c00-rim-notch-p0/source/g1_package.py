# MAIN669 package (Claude): assemble candidate-c00-rim-notch-p0.building from the work dir (README written separately is kept), binding / rollback
# record, SHA256SUMS over every file. Usage: python g1_package.py <work dir> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PK = sys.argv[1:3]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp(r'bld\fbx\SM_W04_Mine_RockMain_C00Notch.fbx', r'fbx\SM_W04_Mine_RockMain_C00Notch.fbx'); cp(r'bld\C00_notch_source.blend', r'source\C00_notch_source.blend')
for st in ('before', 'after'):
    for nm in ('approach-far', 'silhouette', 'grey'): cp(r'views\c00_%s_%s_720.png' % (nm, st), r'views\c00_%s_%s_720.png' % (nm, st))
cp(r'sheet\review-sheet.png', r'views\review-sheet.png'); cp(r'sheet\c00-notch-section.png', r'views\c00-notch-section.png')
for a, b in (('sv\\survey.json', 'survey.json'), ('scan\\scan.json', 'scan.json'), ('scan.json.in', 'scan-candidates.json'), ('final.json.in', 'notch-params.json'), ('fin\\final.json', 'final.json'),
             ('views\\notch-metrics.json', 'notch-metrics.json'), ('bld\\build-report.json', 'build-report.json'), ('bld\\source-check.json', 'source-check.json')):
    cp(a, 'data\\' + b)
for f in ('a1_survey_bl.py', 'b1_notch_bl.py', 'c1_views.py', 'd1_build.py', 'e1_source_bl.py', 'f1_sheet.py', 'g1_package.py'): cp(f, 'source\\' + f)
R = json.load(open(os.path.join(WK, 'bld', 'build-report.json'), encoding='utf-8')); S = json.load(open(os.path.join(WK, 'sv', 'survey.json')))
B = {'instance': 'environment571 C00 only (layout 50cd22f1...)', 'displayMesh': {'fbx': 'fbx/SM_W04_Mine_RockMain_C00Notch.fbx', 'sha256': R['candidate']['sha256'], 'suggestedAsset': 'private to C00, e.g. /Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain_C00Notch'},
     'transform': {k: S['row'][k] for k in ('locationUeCm', 'xAxisUe', 'yAxisUe', 'zAxisUe', 'scale')}, 'transformNote': 'unchanged; the FBX keeps the source raw frame and Lcl Rotation (0, 0, 180)',
     'material': S['row']['material'], 'materialNote': 'unchanged; one slot',
     'collision': 'keep the installed C00 query / collision of the shared RockMain (unchanged). The new display surface lies up to %.1f m inside it at the notch (engineering reviews that space).' % R['cut']['maxRetreatFromOldSurfaceM'],
     'unchanged': ['D03', 'shared SM_W04_Mine_RockMain and every other instance using it', 'all other rocks, lights, exposure, desktop'],
     'rollback': 'rebind C00 display to /Game/World428/Finish568/Meshes/SM_W04_Mine_RockMain (source FBX dbf9ee72...) and drop the private asset; nothing else to revert',
     'changeScope': {'sourceTrianglesChanged': R['sourceTrianglesChanged'], 'sourceTrianglesKeptVerbatim': R['sourceTrianglesKeptVerbatim'], 'newBreakTriangles': {'frontA': R['triangles']['frontBreakA'], 'rearB': R['triangles']['rearBreakB']}}}
json.dump(B, open(os.path.join(PK, 'data', 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
