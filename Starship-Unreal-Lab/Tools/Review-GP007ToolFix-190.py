"""MAIN189 supplement, received during MAIN190. Read-only CPU regression.

Execute only inspected pure kernels/drawing definitions in memory. No author
CLI, output generator, engine, GPU, subprocess, source write or personal save.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import ast, importlib.util, json, math, sys, traceback
from datetime import datetime
from pathlib import Path
sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('review189', LAB/'Tools/Review-GP007R3-189.py')
r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
h, np, R, W = r.h, r.np, r.R, r.W
P = r.ART/'ART-GP-007-interceptor-concept-r3-tool-fix/staging'
E = LAB/'Automation/Evidence/GP007R3-20261027'/('tool-fix-'+datetime.now().strftime('%H%M%S-%f'))


def main():
    E.mkdir(parents=True, exist_ok=False)
    digest = h.sha(P/'SHA256SUMS.txt'); packages = {P: h.inventory(P, digest)}
    m = R(P/'manifest.json')
    assert m['conceptOnly'] and not m['installable'] and not m['unrealVerified'] and not m['artChanged'] and not m['main183Changed']
    assert m['runtimeKeys'] is None and m['runtimeKeysStage6'] is None
    for d in m['dependencies']['packages re-verified (not written)'].values():
        p = r.ART/d['path'].split('/gameplay-art/')[-1]
        packages[p] = h.inventory(p, d['sha256sumsSha256']); assert len(packages[p]) == d['files']
    for rel, expected in m['dependencies']['MAIN-189 evidence (read only)'].items(): assert h.sha(LAB/rel) == expected
    for rel, expected in m['dependencies']['geometry (read-only dump by TRANSIT-01 r1 dump_k01.py; KestrelExterior.blend hash in the r3 manifest)'].items(): assert h.sha(r.ART/rel) == expected
    fixed = h.load_module('gp007_ray_kernel_190', P/'source/gp007_ray_kernel.py')
    gap = h.load_module('gp007_icon_gap_190', P/'source/gp007_icon_gap.py')
    checks = []
    def check(name, passed, **detail):
        checks.append(dict(name=name, passed=bool(passed), **detail))
    work = r.ART/'ART-FUT-TRANSIT-01-concept/work'
    alltri = np.load(work/'k01_tris.npz')['tris'].astype(float)
    objects = R(work/'k01.json')['objects']
    member = R(LAB/'Automation/Evidence/TransitR3-20261026/reference-membership.json')['objects']
    ids = np.repeat(np.arange(len(objects)), [o['triangles'] for o in objects])
    cur = np.array([o['currentImportedAndBound'] for o in member])[ids]
    tri, ids = alltri[cur], ids[cur]; assert len(tri) == 275300
    mesh = fixed.Mesh(tri)
    seams = R(LAB/'Automation/Evidence/GP007R3-20261027/numerical-regression.json')['raySeams']
    seam_rows = []
    for s in seams:
        d = np.array(s['authorTrigDirection']); expected = float(s['exactSharedEdge']['distanceM'])
        for dx in [-1e-7, 0., 1e-7]:
            t, i = fixed.nearest_watertight(mesh, np.array([dx, 1.5, 4.308]), d)
            name = objects[ids[i]]['name']; seam_rows.append(dict(elevation=s['elevationDeg'], originX=dx, distance=t, object=name))
            check('shared seam '+str((s['elevationDeg'], dx)), name=='Hull_SpineRail' and abs(t-expected)<1e-6)
    # Unshared-edge positives/negatives do not rely on the delivered evidence.
    simple = fixed.Mesh(np.array([[[0.,0.,1.],[1.,0.,1.],[0.,1.,1.]], [[1.,0.,1.],[1.,1.,1.],[0.,1.,1.]]]))
    for x,y,want in [(0.5,0.5,True),(0.,0.,True),(1.,1.,True),(-1e-7,.5,False),(1e-7,.5,True),(1+1e-7,.5,False),(.5,1-1e-7,True)]:
        t,_=fixed.nearest_watertight(simple,[x,y,0.],[0.,0.,1.]); check('synthetic edge '+str((x,y)), (t is not None)==want and (t is None or abs(t-1)<1e-12))
    for d in [[0.,0.,-1.],[1.,0.,0.]]:
        check('synthetic behind/parallel '+str(d), fixed.nearest_watertight(simple,[.5,.5,0.],d)[0] is None)
    # Run changed production kernel on each unique sweep ray; compare with prior
    # independent geometry, then verify all three duplicated pod tables.
    delivered = R(P/'data/sightline-r3.json')
    prior = R(LAB/'Automation/Evidence/GP007R3-20261027/run-114531-856442/rays.json')['sweeps']
    cache = {}; mismatches=[]
    for key, v in delivered['azimuth180Sweep'].items():
        turret=key.split('+')[0]; origin=np.array(delivered['pivotsBlenderM'][turret])
        for row, ref in zip(v['rows'],prior[key]['rows'],strict=True):
            el=row['el']; k=(turret,el)
            if k not in cache:
                angle=math.radians(el);d=np.array([math.sin(math.pi)*math.cos(angle),-math.cos(angle),math.sin(angle)])
                t,i=fixed.nearest_watertight(mesh,origin,d); cache[k]=(t,None if i is None else objects[ids[i]]['name'])
            t,name=cache[k]; old=ref['hull'] or {}
            eq=lambda a,b: (a is None and b is None) or (a is not None and b is not None and abs(a-b)<1e-9)
            if name!=row['hullFirstObject'] or name!=old.get('object') or not eq(t,row['hullFirstDistanceM']) or not eq(t,old.get('distance')) or row['state']!=ref['state']:mismatches.append((key,el))
    check('162 kernel rays / 486 delivered pod rows match independent prior evidence', not mismatches, mismatches=mismatches)
    old = R(r.P/'data/sightline-r3.json')
    check('six witnesses unchanged', all(a['hullFirstObject']==b['hullFirstObject'] and a['podIsNewFirstBlocker']==b['podIsNewFirstBlocker'] and a['podEntryDistanceM']==b['podEntryDistanceM'] for a,b in zip(old['witnessRays'],delivered['witnessRays'],strict=True)))
    check('sampled blocker bands unchanged', all(old['azimuth180Sweep'][k]['bandDeg']==v['bandDeg'] for k,v in delivered['azimuth180Sweep'].items()))
    # The masks locate expected strokes independently of the composite under test.
    blank=np.zeros((48,48),np.uint8);body=blank.copy();mod=blank.copy();body[14:29,15:40]=255;mod[14:29,3:7]=255
    comp=np.maximum(body,mod); synthetic={}
    for label, alpha, expected in [('separate',0,True),('merged',255,False),('bridge',120,False),('limit16',16,True),('limit17',17,False)]:
        a=comp.copy();a[14:29,7:15]=alpha
        out=gap.gap_located(a,body,mod,range(14,29));synthetic[label]=out
        check('gap synthetic '+label, out['pass']==expected and out['worst']==alpha)
    for label,a,b,m0 in [('empty',blank,blank,blank),('body_missing',mod,blank,mod),('blank_composite_with_expected_strokes',blank,body,mod),('modifier_missing_in_composite',body,body,mod)]:
        out=gap.gap_located(a,b,m0,range(14,29));synthetic[label]=out
        check('gap synthetic '+label, not out['pass'])
    # Reuse already accepted drawing geometry, only run the new metric. No PNG
    # generation to disk, source scripts or source images are modified.
    fn=r.drawing_functions();from PIL import Image
    rows=R(P/'data/r3-icons.json')['rows'];real={}
    for kind,fname in [('propulsion','g_prop'),('sensor','g_sens'),('power','g_power'),('cooling','g_cool'),('weapon','g_weap')]:
        b=fn['G'](.66,(32,29));fn[fname](b);modpart=fn['G']();fn['modifier'](modpart,'brackets',1.,1.,2.5,3.6)
        for px in (64,48,24):
            key='dmg_'+kind+'_isolated';a=np.asarray(Image.open(r.P/f'icons/{px}/{key}.png').getchannel('A'))
            out=gap.gap_located(a,np.asarray(b.png(px).getchannel('A')),np.asarray(modpart.png(px).getchannel('A')),range(int(px*.3),int(px*.62)))
            row=next(x for x in rows if x['key']==key and x['size']==px)['bracketBodyGap']['after']
            check('actual gap '+str((kind,px)), out==row and (px==24 or out['pass']))
            real[f'{px}/{key}']={k:out[k] for k in ('worst','pass','pairs','status')}
    for p,inv in packages.items():assert all(h.sha(p/n)==v for n,v in inv.items()),str(p)
    W(E/'review.json',dict(task='MAIN189-tool-fix',receiptDuring='MAIN190',package=str(P),manifestSha256=digest,packageEntries=len(packages[P]),actualFiles=len(packages[P])+1,sourceCommit='4140f6c',checks=checks,passed=all(c['passed'] for c in checks),seams=seam_rows,gapSynthetic=synthetic,realGaps=real,protectedPackagesUnchanged=True,gpuVerified=False,engineStarted=False,sourceArtWritten=False,personalSaveAccessed=False,limits=['Reference mesh CPU only; no full firing arc, thermal, stow motion or native mesh acceptance','Author whole CLI and 80-case suite not executed; selected pure production kernels independently checked']))
    print(json.dumps(dict(report=str(E/'review.json'),passed=all(c['passed'] for c in checks),checks=len(checks),failures=[c['name'] for c in checks if not c['passed']]),ensure_ascii=False),flush=True)
    return all(c['passed'] for c in checks)


if __name__=='__main__':
    try: sys.exit(0 if main() else 1)
    except Exception:
        E.mkdir(parents=True,exist_ok=True);(E/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
