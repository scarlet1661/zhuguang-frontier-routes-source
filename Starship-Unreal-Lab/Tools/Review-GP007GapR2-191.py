"""Targeted CPU review of Claude's composite-presence patch; no art writes."""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import importlib.util, sys, json, ctypes, subprocess
from pathlib import Path
from datetime import datetime
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('review190',LAB/'Tools/Review-GP007ToolFix-190.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
r,h,np,R,W=old.r,old.h,old.np,old.R,old.W
P=r.ART/'ART-GP-007-interceptor-concept-r3-tool-fix-r2/staging'
E=LAB/'Automation/Evidence/GP007R3-20261027'/('gap-r2-'+datetime.now().strftime('%H%M%S-%f'))
def main():
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    E.mkdir(parents=True,exist_ok=False)
    digest=h.sha(P/'SHA256SUMS.txt'); packages={P:h.inventory(P,digest)}; m=R(P/'manifest.json')
    assert m['conceptOnly'] and not m['installable'] and not m['artChanged'] and not m['unrealVerified'] and m['runtimeKeys'] is None and m['runtimeKeysStage6'] is None
    for d in m['dependencies']['packages re-verified (not written)'].values():
        p=r.ART/d['path'].split('/gameplay-art/')[-1];packages[p]=h.inventory(p,d['sha256sumsSha256']);assert len(packages[p])==d['files']
    for rel,d in m['dependencies']['Codex evidence (read only)'].items():assert h.sha(LAB/rel)==d
    gap=h.load_module('gap_r2_191',P/'source/gp007_icon_gap.py');checks=[];cases={}
    def check(name,ok,**kw):checks.append(dict(name=name,passed=bool(ok),**kw))
    z=np.zeros((48,48),np.uint8);b=z.copy();a=z.copy();b[14:29,15:40]=255;a[14:29,3:7]=255;u=np.maximum(b,a)
    inputs=[('normal',u,b,a,True),('blank',z,b,a,False),('no_bracket',b,b,a,False),('no_body',a,b,a,False),('empty_locators',z,z,z,False),('missing_locator_body',a,z,a,False),('size_mismatch',u[:40],b,a,False)]
    for side in ('body','bracket'):
        for alpha in (0,150,199):
            c=u.copy()
            if side=='body':c[14:29,15:40]=alpha
            else:c[14:29,3:7]=alpha
            inputs.append((f'{side}_alpha_{alpha}',c,b,a,False))
        c=u.copy()
        if side=='body':c[20,15:40]=0
        else:c[20,3:7]=0
        inputs.append((f'{side}_missing_single_row',c,b,a,False))
    for value in (16,17,120,255):
        c=u.copy();c[14:29,7:15]=value;inputs.append((f'gap_{value}',c,b,a,value<=16))
    for name,c,body,mod,want in inputs:
        for mirrored in (False,True):
            arrays=[x[:,::-1] if mirrored else x for x in (c,body,mod)]
            out=gap.gap_located(*arrays,range(14,29));key=name+('_right' if mirrored else '_left');cases[key]=out
            check(key,out['pass']==want and (want or out['status'] in ('unknown','inconsistent','measured')))
    # Current artwork stays frozen. Render separate locator masks in memory
    # using the same already-reviewed drawing definitions, measure real PNGs.
    fn=r.drawing_functions();from PIL import Image
    rows=R(P/'data/r3-icons.json')['rows'];actual={}
    for kind,fname in [('propulsion','g_prop'),('sensor','g_sens'),('power','g_power'),('cooling','g_cool'),('weapon','g_weap')]:
        body=fn['G'](.66,(32,29));fn[fname](body);mod=fn['G']();fn['modifier'](mod,'brackets',1.,1.,2.5,3.6)
        for px in (64,48,24):
            key='dmg_'+kind+'_isolated';alpha=np.asarray(Image.open(r.P/f'icons/{px}/{key}.png').getchannel('A'))
            result=gap.gap_located(alpha,np.asarray(body.png(px).getchannel('A')),np.asarray(mod.png(px).getchannel('A')),range(int(px*.3),int(px*.62)))
            row=next(x for x in rows if x['key']==key and x['size']==px)['bracketBodyGap']['after']
            check(f'actual_{px}_{key}',result==row and (px==24 or result['pass']));actual[f'{px}/{key}']={k:result[k] for k in ('status','pass','worst','pairs')}
    # Actual CLI exit semantics on tiny synthetic images, source remains read-only.
    env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
    for name,array in [('body',b),('bracket',a),('normal',u),('blank',z)]:Image.fromarray(array).save(E/(name+'.png'))
    cli=[]
    for name,want in [('normal',0),('blank',1),('body',1)]:
        run=subprocess.run([sys.executable,'-B',str(P/'source/gp007_icon_gap.py'),str(E/(name+'.png')),str(E/'body.png'),str(E/'bracket.png'),'14:29'],capture_output=True,text=True,env=env,creationflags=subprocess.CREATE_NO_WINDOW,shell=False,timeout=30)
        parsed=json.loads(run.stdout);check('CLI_'+name,run.returncode==want and parsed['pass']==(want==0));cli.append(dict(case=name,exit=run.returncode,result=parsed))
    for p,files in packages.items():assert all(h.sha(p/n)==v for n,v in files.items())
    result=dict(task='MAIN191-GP007-r3-tool-fix-r2',sourceCommit='c83a4f6',package=str(P),sha256sums=digest,entries=len(packages[P]),actualFiles=len(packages[P])+1,checks=checks,passed=all(c['passed'] for c in checks),synthetic=cases,actual=actual,cli=cli,sourceAndFrozenPackagesUnchanged=True,gpuVerified=False,engineStarted=False,personalSaveAccessed=False,limits=['Only sampled stroke-presence/gap metric; not whole-image semantic matching','24 px remains diagnostic only; actual HUD GPU not verified','Accepted unchanged ray kernel/evidence reused by exact hashes; no new native rays, full arc, stow, heat or load validation','Author full generator/test suite not executed; reviewed production metric and CLI were independently exercised'])
    W(E/'review.json',result);print(json.dumps(dict(report=str(E/'review.json'),passed=result['passed'],checks=len(checks),failures=[c['name'] for c in checks if not c['passed']]),ensure_ascii=False));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
