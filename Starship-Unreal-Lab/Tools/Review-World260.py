"""Fixed CPU-only WORLD01 P1 review; frozen input, evidence outside package."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile,shutil,runpy,math

LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent
KIT=ROOT/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p1'
OUT=LAB/'Automation/Evidence/World260-20261031'
EXPECTED='34114ce699291a1f9f52df243c1be757954ba08738efaf37b540935dc24b7d9c'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
def snapshot():return {p.relative_to(KIT).as_posix():sha(p) for p in KIT.rglob('*') if p.is_file()}
def asset_path(p):
    if p in ['textures/T_W01_qinghe_'+n+'.png' for n in ('plateau_height','plateau_height_far','ownership','region_albedo')]:return KIT/p
    return ROOT/p

def author(refusal=False):
    # Preserve the frozen checker. Its two Python subprocesses must also be windowless.
    original_run=subprocess.run;original_delete=shutil.rmtree
    def child(args,**kw):
        assert isinstance(args,list) and args[:4]==[sys.executable,'-B','-X','utf8']
        assert Path(args[4]) in [KIT/'source/w01s_shots.py',KIT/'source/w01s_qinghe.py']
        assert Path(args[5])==KIT/'source' and Path(args[6])==ROOT
        scratch=Path(args[7]).resolve();tmp=Path(tempfile.gettempdir()).resolve()
        assert scratch.parent==tmp and scratch.name.startswith('w01s-check-')
        kw['creationflags']=subprocess.CREATE_NO_WINDOW;kw['timeout']=360
        return original_run(args,**kw)
    def delete(path,*a,**kw):
        p=Path(path).resolve();tmp=Path(tempfile.gettempdir()).resolve()
        assert p.parent==tmp and p.name.startswith('w01s-check-') and not Path(path).is_symlink()
        return original_delete(path,*a,**kw)
    subprocess.run=child;shutil.rmtree=delete
    target=KIT/'reports/MAIN260-refusal-probe.json' if refusal else OUT/'author-check.json'
    sys.argv=[str(KIT/'source/w01s_check.py'),str(KIT),str(ROOT),'--report',str(target)]
    sys.dont_write_bytecode=True
    runpy.run_path(str(KIT/'source/w01s_check.py'),run_name='__main__')

def check():
    assert sha(KIT/'SHA256SUMS.txt')==EXPECTED
    before=snapshot();assert len(before)==174
    listed={line[66:]:line[:64] for line in (KIT/'SHA256SUMS.txt').read_text('utf-8-sig').splitlines() if line.strip()}
    assert len(listed)==173 and set(before)==set(listed)|{'SHA256SUMS.txt'}
    assert all(before[n]==h for n,h in listed.items())
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'package-before.json').exists():
        assert read(OUT/'package-before.json')==before and not (OUT/'author-check.log').exists()
    else:write(OUT/'package-before.json',before)
    layers=read(KIT/'data/layers-p1.json');refs={a['path']:a['sha256'] for l in layers['layers'] for a in l['assets']}
    assert all(asset_path(p).is_file() and sha(asset_path(p))==h for p,h in refs.items())
    write(OUT/'references-before.json',refs)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
    opts=dict(cwd=LAB,env=env,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW,timeout=900)
    cmd=[sys.executable,'-X','utf8','-B',str(Path(__file__).resolve())]
    print('174 frozen files verified; CPU checker starting; log '+str(OUT/'author-check.log'),flush=True)
    with (OUT/'author-check.log').open('w',encoding='utf-8') as log:r=subprocess.run(cmd+['--author'],stdout=log,**opts)
    assert r.returncode==0,('Author checker failed',r.returncode)
    ar=read(OUT/'author-check.json');assert ar['pass'] and ar['passed']==ar['total']==13
    with (OUT/'report-refusal.log').open('w',encoding='utf-8') as log:r=subprocess.run(cmd+['--refusal'],stdout=log,**opts)
    assert r.returncode==2 and not (KIT/'reports/MAIN260-refusal-probe.json').exists()
    after=snapshot();write(OUT/'package-after.json',after);assert after==before
    assert all(sha(asset_path(p))==h for p,h in refs.items())
    write(OUT/'independent-check.json',dict(task='MAIN260',passed=True,package=str(KIT),packageSha256=EXPECTED,
          files=len(before),hashes=len(listed),uniqueAssetReferences=len(refs),authorChecks=13,
          packageUnchanged=True,referencedAssetsUnchanged=True,reportInsidePackageRefused=True,
          subprocessPolicy='Only two fixed Python data generators in checked temporary scratch; CREATE_NO_WINDOW; no engine or GPU',
          limitations=['Author historical mutation/report-mode records retained, not independently replayed here',
                       'CPU composite depth metrics are not native renderer or collision proof'],
          unrealVerified=False,gpuVerified=False,installed=False))
    print('MAIN260 CPU checker 13/13; frozen package and references unchanged.',flush=True)

def integration():
    """Check native-input precision and mask support without invoking a renderer."""
    import numpy as np
    from PIL import Image
    prior=read(OUT/'independent-check.json');assert prior['passed']
    assert snapshot()==read(OUT/'package-after.json')
    materials=read(KIT/'data/materials-p1.json')
    rows=[];arrays={}
    for m in materials['maps']:
        if not m.get('new'):continue
        p=KIT/m['path'];a=np.array(Image.open(p));arrays[p.stem]=a
        assert sha(p)==m['sha256'] and a.shape[:2]==(2048,2048)
        bits=p.read_bytes()[24]
        expected=16 if m['channels']=='L16' else 8
        assert bits==expected
        rows.append(dict(file=m['path'],sha256=sha(p),pngBitDepth=bits,
                         shape=list(a.shape),dtype=str(a.dtype),minimum=int(a.min()),maximum=int(a.max()),
                         colourSpace=m['colourSpace']))
    assert len(rows)==4
    mask=arrays['T_W01_qinghe_ownership']
    assert np.array_equal(np.unique(mask),[0,128,255])
    # Test the declared nearest/bilinear threshold at edges and corners, including
    # outside the terrain footprint. No ordinary mip or compression assumption.
    edges=np.linspace(17400,18200,1601);cross=np.linspace(-18200,18200,257)
    xx,yy=np.meshgrid(edges,cross);points=[]
    for sx in (-1,1):
        for sy in (-1,1):
            points.append(np.stack([sx*xx.ravel(),sy*yy.ravel()],axis=1))
            points.append(np.stack([sy*yy.ravel(),sx*xx.ravel()],axis=1))
    pts=np.concatenate(points);px=(pts[:,0]+160000)/320000*2048-.5
    py=(160000-pts[:,1])/320000*2048-.5
    ix=np.floor(px).astype(int);iy=np.floor(py).astype(int);fx=px-ix;fy=py-iy
    m=mask.astype(float)
    bilinear=(m[iy,ix]*(1-fx)+m[iy,ix+1]*fx)*(1-fy)+(m[iy+1,ix]*(1-fx)+m[iy+1,ix+1]*fx)*fy
    nearest=m[np.floor(py+.5).astype(int),np.floor(px+.5).astype(int)]
    outside=np.max(np.abs(pts),axis=1)>=18000
    erroneous={name:int(np.count_nonzero((v>=192)&outside)) for name,v in [('nearest',nearest),('bilinear',bilinear)]}
    assert not any(erroneous.values())
    hidden=np.nonzero(mask>=192)
    extent=max(float(np.max(np.abs(-160000+(hidden[1]+.5)*156.25))),
               float(np.max(np.abs(160000-(hidden[0]+.5)*156.25))))
    report=dict(task='MAIN260',passed=True,scope='CPU native-input review, no native import',
                textures=rows,heightQuantisationMetres=4000/65535,
                heightMaxRoundToNearestErrorMetres=2000/65535,
                mask=dict(points=len(pts),outsideFootprintHidden=erroneous,
                          hiddenTexelCentresMaxAbsMetres=extent,filter='base level only; threshold >=192'),
                requirements=['Retain 16-bit linear height precision; verify decoded values after Unreal import',
                              'Do not use averaged mip/compressed ownership as an unconditional hole mask',
                              'Terrain readiness and depth coverage must gate shell removal; altitude alone is insufficient',
                              'Collision ownership stays on existing local geometry; shell is visual only'],
                unrealVerified=False,gpuVerified=False,installed=False)
    assert snapshot()==read(OUT/'package-after.json')
    write(OUT/'integration-input-check.json',report)
    print('MAIN260 native-input CPU checks passed; no frozen files changed.',flush=True)

if __name__=='__main__':
    if sys.argv[1:]==['--check']:check()
    elif sys.argv[1:]==['--author']:author()
    elif sys.argv[1:]==['--refusal']:author(True)
    elif sys.argv[1:]==['--integration']:integration()
    else:raise SystemExit('Fixed --check only')
