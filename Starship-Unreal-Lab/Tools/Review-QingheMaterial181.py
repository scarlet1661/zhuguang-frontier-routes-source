"""Independent read-only material delivery review. Never executes artist scripts."""
from pathlib import Path
import importlib.util,json,hashlib,datetime,struct
import numpy as np
from PIL import Image
LAB=Path(__file__).resolve().parents[1]
ROOT=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-GP-006D-qinghe-terrain-material'
OUT=LAB/'Automation/Evidence/QingheMaterial-20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def run():
    spec=importlib.util.spec_from_file_location('q',LAB/'Tools/Review-Qinghe177.py');q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
    checks=[];metrics={}
    def ck(n,b,**kw):checks.append(dict(name=n,passed=bool(b),**kw))
    packs=[q.h.verify_package(ROOT/n) for n in ('staging','staging-r2')];root=ROOT/'staging';supp=ROOT/'staging-r2'
    m=read(root/'manifest.json');sm=read(supp/'manifest.json')
    ck('r1 and r2 exact files and all SHA256',True,counts=[p['count'] for p in packs])
    ck('supplement pins unchanged r1',sm['dependsOn']['manifestSha256']==sha(root/'manifest.json') and sm['dependsOn']['sha256sumsSha256']==sha(root/'SHA256SUMS.txt'))
    for d in m['dependsOn']:
        folder=ROOT.parent/d['staging'];p=q.h.verify_package(folder)
        ck(d['staging']+' frozen dependency',sha(folder/'SHA256SUMS.txt')==d['sha256sumsSha256'] and p['count']==d['files'])
    meta=read(supp/'data/texture-metadata.json');stats=read(root/'data/texture-stats.json')
    ck('18 texture metadata rows',len(meta['textures'])==len(m['textures'])==18)
    for row in meta['textures']:
        path=root/row['file'];raw=path.read_bytes();w,h,bits,ctype=struct.unpack('>IIBB',raw[16:26]);channels={0:1,2:3,4:2,6:4}[ctype]
        ck(path.stem+' hash and PNG metadata',sha(path)==row['sha256'] and (w,h,bits,channels)==(row['width'],row['height'],row['bitsPerChannel'],row['channels']))
        with Image.open(path) as im:im.verify()
        ck(path.stem+' colourspace and scale',row['colourSpace']==('sRGB' if '_BC_' in path.name else 'linear') and row['tileM']>0)
    for layer,st in stats['layers'].items():
        def tex(role):return np.asarray(Image.open(root/'textures'/f'T_QH_{layer}_{role}_2k.png'),dtype=np.float32)/(65535 if role=='H' else 255)
        bc=tex('BC');rough=tex('R');height=tex('H');normal=tex('N')*2-1
        linear=np.where(bc<=.04045,bc/12.92,((bc+.055)/1.055)**2.4);means=linear.mean((0,1),dtype=np.float64)
        ck(layer+' independent albedo and roughness match metadata',np.max(abs(means-np.array(st['meanAlbedoLinear'])))<.001 and abs(float(rough.mean())-st['meanRoughness'])<.001)
        lengths=np.linalg.norm(normal,axis=2);normal/=lengths[:,:,None]
        physical=height*(st['heightRangeM'][1]-st['heightRangeM'][0]);px=st['tileM']/height.shape[1]
        dx=(np.roll(physical,-1,1)-np.roll(physical,1,1))/(2*px);dy=(np.roll(physical,-1,0)-np.roll(physical,1,0))/(2*px)
        expected=np.stack([-dx*st['normalStrength'],-dy*st['normalStrength'],np.ones_like(dx)],2);expected/=np.linalg.norm(expected,axis=2)[:,:,None]
        angle=np.rad2deg(np.arccos(np.clip((normal*expected).sum(2),-1,1)))
        ck(layer+' normal matches height derivatives / DirectX convention',float(angle.max())<1 and float(normal[:,:,2].min())>0 and float(abs(lengths-1).max())<.008)
        inner=[float(abs(np.diff(linear,axis=a)).mean()) for a in (1,0)];wrap=[float(abs(linear[:,0]-linear[:,-1]).mean()),float(abs(linear[0]-linear[-1]).mean())]
        metrics[layer]=dict(meanAlbedo=means.tolist(),meanLuminance=float(means@np.array([.2126,.7152,.0722])),roughness=float(rough.mean()),normalMaxAngleDeg=float(angle.max()),normalP99AngleDeg=float(np.percentile(angle,99)),seamToInteriorRatios=[v/i for v,i in zip(wrap,inner)])
        ck(layer+' wrapping finite / no extreme edge discontinuity',max(metrics[layer]['seamToInteriorRatios'])<3)
    render=read(root/'data/render-params.json');views={v['file']:v for v in render['views']}
    for key,a in views.items():
        if '_old.' not in key:continue
        name=key.replace('_old.','_new.');b=views.get(name,{})
        aa={k:v for k,v in a.items() if k!='file'};bb={k:v for k,v in b.items() if k!='file'}
        ck(key+' paired render settings unchanged',aa==bb and a['device']=='CPU' and (root/'previews'/key).exists() and (root/'previews'/name).exists())
    ck('nine comparison pairs',len(views)==18)
    # Independent mathematical endpoint and convex-mixture checks, no GPU assumption.
    rng=np.random.default_rng(181);h=rng.random((20000,3));w=rng.random((20000,3))
    f=lambda H,W:np.clip(-.35+1.7*np.clip(H+2*W-1,0,1),0,1)
    ck('height blending preserves zero and one endpoints',np.max(f(h,0))==0 and np.min(f(h,1))==1)
    t=f(h,w);weights=np.stack([(1-t[:,0])*(1-t[:,1])*(1-t[:,2]),t[:,0]*(1-t[:,1])*(1-t[:,2]),t[:,1]*(1-t[:,2]),t[:,2]],1)
    ck('20000 height blends conserve finite nonnegative layer weight',np.isfinite(weights).all() and np.min(weights)>=0 and np.max(abs(weights.sum(1)-1))<1e-12)
    memory=read(supp/'data/memory-record.json');runs=memory['runs'];ok=[r for r in runs if r['exitCode']==0]
    ck('author memory records include bounded generation and deliberate failure',len(ok)==12 and all(r['capApplied'] and r['peakCommitMB']<4096 for r in ok) and memory['capTest']['exitCode']!=0 and memory['capTest']['stopped'])
    # Late r3/r4 delivery: additive immutable supplements, not replacement of
    # the already approved source textures. Never execute their generators.
    for folder in ('staging-r3','staging-r4'):
        pack=q.h.verify_package(ROOT/folder);packs.append(pack);manifest=read(ROOT/folder/'manifest.json')
        for dep in manifest['dependsOn']:
            ck(folder+' pins '+dep['staging'],sha(ROOT/dep['staging']/'SHA256SUMS.txt')==dep['sha256sumsSha256'])
    r4=ROOT/'staging-r4';r4m=read(r4/'manifest.json');ws=read(r4/'data/water-normals-stats.json')
    for row in r4m['textures']:
        p=r4/row['file'];raw=p.read_bytes();a=np.asarray(Image.open(p),dtype=np.float32)/255*2-1;length=np.linalg.norm(a,axis=2);n=a/length[:,:,None]
        layer='Ripple' if 'Ripple' in p.name else 'Swell';slope=np.rad2deg(np.arccos(np.clip(n[:,:,2],-1,1)));stat=ws['runs']['1024'][layer]['maps'][layer]
        ck(p.stem+' metadata hash unit normals',sha(p)==row['sha256'] and struct.unpack('>IIBB',raw[16:26])==(1024,1024,8,2) and abs(length-1).max()<.008 and n[:,:,2].min()>0)
        ck(p.stem+' independent slope statistics',abs(float(slope.mean())-stat['slopeDegMeanP99'][0])<.2 and abs(float(np.percentile(slope,99))-stat['slopeDegMeanP99'][1])<.2)
        metrics[layer]=dict(meanSlopeDeg=float(slope.mean()),p99SlopeDeg=float(np.percentile(slope,99)),tileM=row['tileM'])
    views4=read(r4/'data/render-params.json')['views'];groups={}
    for v in views4:groups.setdefault(v['file'].rsplit('_',1)[0],[]).append(v)
    ck('r4 twelve comparisons in four matched triplets',len(views4)==12 and len(groups)==4)
    for name,vs in groups.items():
        ck(name+' fixed camera lighting exposure',len(vs)==3 and all({k:x for k,x in v.items() if k!='file'}=={k:x for k,x in vs[0].items() if k!='file'} for v in vs) and all((r4/'previews'/v['file']).exists() for v in vs))
    cap=read(r4/'data/cap-failstop-test.json')
    ck('r4 default failed-cap stops with no files (author evidence)',len(cap['cases'])==6 and all(r['exitCode']==3 and not r['filesWritten'] for r in cap['cases'] if r['case']=='capFailSimulated'))
    probe=read(ROOT/'staging-r3/manifest.json')['probe'];tree=q.parse_fbx(ROOT/'staging-r3'/probe['fbxFile']);g=q.children(next(n for n in tree if n['name']=='Objects'),'Geometry')[0]
    raw=np.array(q.value(g,'PolygonVertexIndex'));loops=np.where(raw<0,-raw-1,raw);cols=q.attr(g,'LayerElementColor','Colors','ColorIndex',4,loops)
    expected=np.array([[v,0,0,1] for v in np.linspace(0,1,11)]+[[0,v,0,1] for v in np.linspace(0,1,11)]+[[0,0,v,1] for v in np.linspace(0,1,11)]+[[v,v,v,1] for v in np.linspace(0,1,11)])
    ck('r3 44 colour patches preserve 11 source values',all(np.min(np.max(abs(cols-e),axis=1))<1e-6 for e in expected) and set(np.round(cols.ravel(),6))==set(np.round(expected.ravel(),6)))
    # Evidence review only: do not claim independent memory execution.
    result=dict(task='MAIN181',passed=all(c['passed'] for c in checks),checks=checks,metrics=metrics,packages=packs,sourceScriptsExecuted=False,authorMemoryRecordIndependentlyExecuted=False,gpuVerified=False,visualReview='Four CPU comparison boards inspected. Terrain readability improved; far parcel repetition/uniform rows and oblique moire remain. G1 opaque glass and W1 green-grey river preferred as isolated candidates; G2 empty greenhouse looks white. Sample boundary intentional.',limits=['No temporal shimmer, Unreal pixels or GPU cost acceptance','W1 Blender preview is a stand-in, not UE SingleLayerWater','r3 colour probe source checked; actual terrain native weights independently checked by commandlet','Site-local projection required; native vertex colour semantics measured before gamma changes'])
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'source-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(passed=result['passed'],checks=len(checks),failed=[c for c in checks if not c['passed']],metrics=metrics),ensure_ascii=False),flush=True)
    return result
if __name__=='__main__':raise SystemExit(0 if run()['passed'] else 1)
