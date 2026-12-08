"""MAIN184 read-only delivery review; CPU-only, fresh synthetic test outputs."""
from pathlib import Path
import ctypes, datetime, hashlib, importlib.util, json, os, shutil, subprocess, sys, uuid
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material'
SRC=ROOT/'staging-r5'
EV=LAB/'Automation/Evidence/QingheR5-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def module(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def fingerprint():return {p.relative_to(ROOT).as_posix():sha(p) for d in ('staging','staging-r2','staging-r3','staging-r4','staging-r5') for p in (ROOT/d).rglob('*') if p.is_file()}
def main():
    assert sys.platform=='win32' and not ctypes.windll.shell32.IsUserAnAdmin()
    ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
    EV.mkdir(parents=True,exist_ok=True)
    run=EV/('source-'+datetime.datetime.now().strftime('%H%M%S')+'-'+uuid.uuid4().hex[:8]);run.mkdir()
    checks=[]
    def check(name,ok,detail=None):checks.append(dict(name=name,passed=bool(ok),detail=detail))
    before=fingerprint();write(run/'source-before.json',before)
    checksums=sha(SRC/'SHA256SUMS.txt');check('r5 receipt exact SHA',checksums=='fc74533c98bd1fc843b1bddd77c127b0a624dfc8737b14f49192937face599b0')
    actual={p.relative_to(SRC).as_posix() for p in SRC.rglob('*') if p.is_file()};listed={}
    for line in (SRC/'SHA256SUMS.txt').read_text().splitlines():
        h,rel=line.split(None,1);rel=rel.lstrip('*');p=(SRC/rel).resolve();assert p.is_relative_to(SRC.resolve());listed[rel]=h;check('hash '+rel,p.is_file() and sha(p)==h)
    fl=read(SRC/'FILELIST.json');check('exact delivery membership',actual==set(listed)|{'SHA256SUMS.txt'});check('FILELIST count',fl['count']==len(fl['files']))
    for r in fl['files']:check('FILELIST '+r['file'],sha(SRC/r['file'])==r['sha256'] and (SRC/r['file']).stat().st_size==r['bytes'])
    manifest=read(SRC/'manifest.json')
    for dep in manifest['dependsOn']:check('dependency '+dep['staging'],sha(ROOT/dep['staging']/'SHA256SUMS.txt')==dep['sha256sumsSha256'])
    for group,items in manifest['exactDependencies'].items():
        for rel,h in items.items():
            if rel.startswith(('staging-near-r2','staging-far')):p=ROOT.parent/'ART-GP-006C-qinghe'/rel
            elif rel.startswith('ART-GP-'):p=ROOT.parent/rel
            elif rel=='msyh.ttc':p=Path('C:/Windows/Fonts/msyh.ttc')
            else:p=ROOT/rel
            if not p.exists() and rel.startswith(('staging-near-r2','staging-far')):
                matches=list(ROOT.parent.glob('*/'+rel));assert len(matches)==1; p=matches[0]
            check('exact dependency '+rel,p.exists() and sha(p)==h)
    # Execute byte-identical source copies. Wrapper only changes process launch/error UI policy.
    scripts=run/'scripts';scripts.mkdir()
    for f in ('run_textures_sequential.py','gen_terrain_textures.py','capjob.py','field_r5_reference.py','check_hlsl_float32.py'):shutil.copy2(SRC/'source/scripts'/f,scripts/f)
    wrapper=run/'no_window.py';wrapper.write_text('''import ctypes,runpy,subprocess,sys,os
assert not ctypes.windll.shell32.IsUserAnAdmin()
ctypes.windll.kernel32.SetErrorMode(0x0001|0x0002|0x8000)
sys.dont_write_bytecode=True
P=subprocess.Popen
def launch(*a,**k):
 k['creationflags']=k.get('creationflags',0)|subprocess.CREATE_NO_WINDOW
 k['shell']=False
 return P(*a,**k)
subprocess.Popen=launch
target=sys.argv[1];sys.argv=sys.argv[1:];sys.path.insert(0,os.path.dirname(target));runpy.run_path(target,run_name='__main__')
''',encoding='utf-8')
    def execute(args,name):
        with (run/(name+'.log')).open('wb') as f:
            p=subprocess.Popen([sys.executable,'-B',str(wrapper)]+list(map(str,args)),stdout=f,stderr=subprocess.STDOUT,cwd=run,env=os.environ.copy(),creationflags=subprocess.CREATE_NO_WINDOW,shell=False)
            try:return p.wait(timeout=90)
            except BaseException:p.kill();p.wait();raise
    def step(name,cap=2,env=None,expect=None):
        files=[f'T_QH_{name}_{r}_128.png' for r in ('BC','R','H','N')] if name in ('Base','Rock','Field','Wet') else [f'T_QH_{name}_LUT.png'] if name.startswith('Parcel') and name!='Parcel' else [f'T_QH_{name}_{64 if name=="Macro" else 128}.png']
        if name=='Parcel':files=['T_QH_FieldParcel_128.png']
        return dict(name=name,script='gen_terrain_textures.py',args=['--size','128','--layers',name],capGB=cap,env=env or {},expect=files if expect is None else expect)
    cases=[]
    for name,steps,expected,stop in [
        ('success',[step(n) for n in ('Base','Rock','Field','Wet','Macro','Parcel','ParcelBands','ParcelRandom')],0,None),
        ('cap-failure',[step('Base'),step('Rock',env={'QH_SIMULATE_CAP_FAIL':'1'}),step('Field')],3,1),
        ('memory-failure',[step('Base'),step('Rock'),step('Field',cap=.05),step('Wet')],1,2),
        ('missing-output',[step('Base'),step('Rock',expect=['absent.png']),step('Field')],4,1),
        ('stale-output',[step('Base'),step('Rock')],5,-1)]:
        case=run/name;case.mkdir();out=case/'out';plan=case/'plan.json';record=case/'record.json';write(plan,dict(steps=steps))
        if name=='stale-output':out.mkdir();(out/'sentinel.txt').write_text('keep')
        code=execute([scripts/'run_textures_sequential.py','--plan',plan,'--out',out,'--record',record],name);r=read(record) if record.exists() else {}
        ok=code==expected and r.get('exitCode')==expected
        if stop is not None:ok=ok and all(s.get('state')=='notStarted' and 'pid' not in s for s in r.get('steps',[])[stop+1:]) and len(r.get('steps',[]))==len(steps)
        else:ok=ok and all(s.get('state')=='done' for s in r.get('steps',[]))
        check('driver '+name,ok,dict(code=code,record=str(record)));cases.append(dict(name=name,passed=ok,code=code,record=str(record)))
    for name in ('ParcelBands','ParcelRandom'):check('deterministic '+name,sha(run/'success/out'/f'T_QH_{name}_LUT.png')==sha(SRC/'textures'/f'T_QH_{name}_LUT.png'))
    # Malformed successful subprocess statistics must stop, and ideally retain a structured failure.
    (scripts/'bad_stats.py').write_text('''import argparse,pathlib
p=argparse.ArgumentParser();p.add_argument('--out');p.add_argument('--stats');p.add_argument('--cap-gb');a=p.parse_args();pathlib.Path(a.stats).write_text('{broken')
''',encoding='utf-8')
    case=run/'malformed-stats';case.mkdir();plan=case/'plan.json';record=case/'record.json'
    write(plan,dict(steps=[dict(name='bad',script='bad_stats.py',args=[],capGB=2,expect=[]),step('Field')]))
    code=execute([scripts/'run_textures_sequential.py','--plan',plan,'--out',case/'out','--record',record],'malformed-stats')
    anomaly=dict(case='malformed-stats',code=code,laterOutputAbsent=not (case/'out/T_QH_Field_BC_128.png').exists(),structuredRecordWritten=record.exists())
    check('malformed statistics stop before next layer',code!=0 and anomaly['laterOutputAbsent'])
    # Submitted float32 transcription + independent reference/distance/periodicity probes; no GPU shader claims.
    assert execute([scripts/'check_hlsl_float32.py',SRC/'textures',SRC/'data/field-r5-test-vectors.json',run/'float32.json'],'float32')==0
    check('40 float32 transcription points',read(run/'float32.json')['passed'])
    ref=module('qh184ref',scripts/'field_r5_reference.py');luts=ref.load_luts(SRC/'textures/T_QH_ParcelBands_LUT.png',SRC/'textures/T_QH_ParcelRandom_LUT.png')
    rng=np.random.default_rng(184);xy=rng.uniform([-700,250],[700,1100],(12000,2));a=ref.contour(xy[:,0],xy[:,1],luts);b=ref.contour(xy[:,0]+240,xy[:,1],luts)
    periodic=float(np.mean(np.isclose(a['crop'],b['crop']) & (a['band']==b['band']) & (a['seg']==b['seg'])))
    check('B not exact 240m repeat',periodic<.1,periodic)
    fd=ref.fade(np.array([0,60,130,200,600]))[0];check('distance fade endpoints',np.allclose(fd,[0,0,.5,1,1]))
    ff=ref.fade_footprint((8/11)/np.array([1,2,3,4,8]));check('pixel footprint endpoints',np.allclose(ff,[1,1,.5,0,0]))
    # Recompute central-difference image footprint at eye height (horizontal ground, 90deg horizontal FOV).
    dist=np.array([10,15,30,60,120]);h=1.6;dx=2*dist/1920;dy=(dist**2+h*h)/h*(2/1920);fp=np.maximum(dx,dy);af=ref.fade_footprint(fp)
    numerical=dict(samples=12000,exact240mParcelRepeatFraction=periodic,radialAreaFraction=float(a['radial'].mean()),footprintProbe=dict(width=1920,height=1080,horizontalFov=90,eyeHeightM=h,distanceM=dist.tolist(),worstMetresPerPixel=fp.tolist(),rowFade=af.tolist()),limitations=['numeric formula/transcription only; not GPU or animation validation','CPU preview distance-only still leaves grazing-angle rows; engine must add footprint fade'])
    check('finite bounded candidate outputs',all(np.isfinite(v).all() for v in a.values()) and np.min(luts[0][...,1])>0)
    check('source unchanged',before==fingerprint())
    result=dict(task='MAIN184',passed=all(c['passed'] for c in checks),checks=checks,deliverySha256=checksums,deliveryFiles=len(actual),batchCases=cases,toolRobustnessGap=anomaly,numeric=numerical,gpuVerified=False,run=str(run),candidate='B with distance and pixel-footprint fade',sourceUnchanged=before==fingerprint())
    write(run/'review.json',result);write(EV/'source-review.json',result);print(json.dumps({k:result[k] for k in ('passed','deliveryFiles','toolRobustnessGap','numeric','run')}));return 0 if result['passed'] else 1
if __name__=='__main__':sys.exit(main())
