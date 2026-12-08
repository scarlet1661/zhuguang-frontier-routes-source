"""MAIN188: CPU-only review of delivered WORLD01 r2 pixels, masks and measurements.
No engine, image windows, artist-source writes or player/Unity access.
"""
import os
os.environ.update(OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import ast, ctypes, hashlib, importlib.util, itertools, json, math, sys, traceback
from pathlib import Path
from datetime import datetime, timezone, timedelta
sys.dont_write_bytecode=True
if os.name=='nt':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    assert not ctypes.windll.shell32.IsUserAnAdmin()
import numpy as np
from PIL import Image, ImageDraw
LAB=Path(__file__).resolve().parents[1];ROOT=LAB.parent;ART=ROOT/'Starship-Interior/artifacts/gameplay-art'
P=ART/'ART-FUT-WORLD-01-proposal-r2/staging';OLD=ART/'ART-FUT-WORLD-01-proposal/staging'
E=LAB/'Automation/Evidence/WorldR2-20261027'
DIGEST='018653104e8bbd93a97c6e60ac49932680bb071a7437e18293c5c645178d979e'
R=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    E.mkdir(exist_ok=False)
    sp=importlib.util.spec_from_file_location('receipt187',LAB/'Tools/Review-TransitR4-187.py')
    helper=importlib.util.module_from_spec(sp);sp.loader.exec_module(helper)
    before=helper.inventory(P,DIGEST)
    old=helper.inventory(OLD,'5f6a0f451141e3154e3d0d78f3f71cfbf144dd3882120255107e91da51814f60')
    assert len(before)==25 and len(old)==10
    m=R(P/'manifest.json');d=R(P/'data/world-01-r2-mainform.json')
    assert m['conceptOnly'] and not m['installable'] and not m['unrealVerified'] and d['noThreshold']
    assert not any(Path(n).suffix.lower() in {'.fbx','.blend','.umap','.uasset','.exe','.dll'} for n in before)
    deps={}
    for n,expected in m['provenance'].items():
        if n=='ArtRequests.md section' or n.endswith('ArtRequests.md'):continue
        p=LAB/n if n.startswith('Automation/') else ROOT/n
        assert sha(p)==expected,n;deps[n]=expected
    for n,expected in m['dependencies']['r1 inputs read'].items():assert old[n]==expected
    for n,values in m['localDiff']['source (frozen r1 copy, unchanged)'].items():
        assert sha(OLD/'source'/n)==sha(P/'source'/n)==values['r1']==values['r2']
    font=Path(os.environ['WINDIR'])/'Fonts/msyh.ttc'
    assert sha(font)==m['dependencies']['font (board text only, not shipped)']['msyh.ttc']
    regions=R(OLD/'data/world-01-proposal.json')['regions'];places=['start','industrial','border','frontier']
    assert [r['id'] for r in regions[:4]]==places
    # Only already inspected pure drawing definitions, never the author's top-level writer/packager.
    source=P/'source/world01_r2_mainform.py';tree=ast.parse(source.read_text(encoding='utf-8-sig'))
    defs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'hexc','sky','terrain','scene'}]
    assert {n.name for n in defs}=={'hexc','sky','terrain','scene'}
    ns={'np':np,'math':math,'Image':Image,'ImageDraw':ImageDraw,'W':960,'H':300}
    exec(compile(ast.Module(body=defs,type_ignores=[]),str(source),'exec'),ns)
    colours={};masks={};source_reproduction={};baseline=Image.open(OLD/'boards/WORLD-01-far-silhouettes.png').convert('RGB')
    for i,p in enumerate(places):
        colours[p]={};masks[p]={};source_reproduction[p]={}
        for revision in ['r1','r2']:
            ci=Image.open(P/f'colour/colour-{p}-{revision}.png');mi=Image.open(P/f'masks/mainform-{p}-{revision}.png')
            assert ci.mode=='RGB' and mi.mode=='L' and ci.size==mi.size==(960,300)
            assert set(np.unique(np.asarray(mi)).tolist())=={0,255}
            for mode,image in [('color',ci),('mask',mi)]:
                reproduced=ns['scene'](regions[i],100+i,mode,revision)
                assert np.array_equal(np.asarray(image),np.asarray(reproduced)),(p,revision,mode)
            if revision=='r1':
                y=44+i*(300+26);crop=baseline.crop((12,y,972,y+300))
                assert np.array_equal(np.asarray(ci),np.asarray(crop)),p
            colours[p][revision]=ci.copy();masks[p][revision]=mi.copy();source_reproduction[p][revision]=True
    unchanged={}
    for p in ['start','industrial']:
        unchanged[p]=dict(colour=sha(P/f'colour/colour-{p}-r1.png')==sha(P/f'colour/colour-{p}-r2.png'),mask=sha(P/f'masks/mainform-{p}-r1.png')==sha(P/f'masks/mainform-{p}-r2.png'))
        assert all(unchanged[p].values())
    metrics={};detail={}
    for rev in ['r1','r2']:
        metrics[rev]={};detail[rev]={}
        for a,b in itertools.combinations(places,2):
            key=a+'~'+b;entry=d[rev][key]
            colour=np.abs(np.asarray(colours[a][rev].resize((64,20),Image.Resampling.BOX),float)-np.asarray(colours[b][rev].resize((64,20),Image.Resampling.BOX),float))/255
            values=[float(colour.mean()),float(colour[:6].sum()/colour.sum())]
            for size in [(64,20),(32,10)]:
                diff=np.abs(np.asarray(masks[a][rev].resize(size,Image.Resampling.BOX),float)-np.asarray(masks[b][rev].resize(size,Image.Resampling.BOX),float))/255
                values.append(float(diff.mean()))
            assert len(entry)==4 and list(entry.values())==[round(v,3) for v in values],(rev,key)
            assert m['metrics'][rev][key]==entry
            metrics[rev][key]=dict(zip(['wholeImageColourDifference64','upper30PercentShare','mainFormDifference64','mainFormDifference32'],[round(v,3) for v in values]))
            detail[rev][key]=values
    # Verify board thumbnails, including white foreground mask -> black displayed silhouette.
    board=Image.open(P/'boards/WORLD-01-r2-main-form.png').convert('RGB')
    rows=[('start','r1'),('industrial','r1'),('border','r1'),('border','r2'),('frontier','r1'),('frontier','r2')]
    for i,(p,rev) in enumerate(rows):
        y=110+i*186
        for size,x in [((64,20),1024),((32,10),1460)]:
            for kind,dy in [('colour',0),('mask',66)]:
                im=(colours if kind=='colour' else masks)[p][rev].resize(size,Image.Resampling.BOX)
                if kind=='mask':im=Image.fromarray(255-np.asarray(im)).convert('RGB')
                expected=im.resize((192,60),Image.Resampling.NEAREST)
                assert np.array_equal(np.asarray(expected),np.asarray(board.crop((x,y+dy,x+192,y+dy+60)))),(p,rev,kind,size)
    assert helper.inventory(P,DIGEST)==before
    report=dict(task='MAIN188',time=datetime.now(timezone(timedelta(hours=-4))).isoformat(),status='CPU evidence ready; reviewer decision pending',package=dict(path=str(P.relative_to(ROOT)),sha256Sums=DIGEST,entries=len(before),actualFiles=len(before)+1,sourceUnchanged=True),dependenciesChecked=deps,sourcePixelReproduction=source_reproduction,r1BoardCropMatchPlaces=places,unchangedStartIndustrial=unchanged,maskPolarity='raw L: 255 physical main form, 0 other; board inverts to black main form; 960x300 binary source',metrics=metrics,unroundedMetricValues=detail,boardThumbnailsChecked=24,rawImagesChecked=16,boardViewed=True,limitations=['CPU procedural 2D concepts only, no Unreal or world-distance/physical-scale budget','Metrics are descriptive pixel differences, not human recognition thresholds','Anomaly has no new raster in r2; preserved r1 source hash, not independently re-rendered anomaly'],engineRun=False,gpuUsed=False,artInstalled=False,personalSaveAccessed=False,unityAccessed=False,desktopChanged=False,activeBackgroundTasks=[],findings=[])
    write(E/'review.json',report)
    print(json.dumps(dict(result='CPU source/mask/measurement checks passed',files=26,images=16,boardThumbnails=24,startBorder=metrics['r2']['start~border']),ensure_ascii=True))

if __name__=='__main__':
    try:main()
    except Exception as error:
        if E.is_dir():write(E/'review-failure.json',dict(error=type(error).__name__,reason=str(error),traceback=traceback.format_exc()))
        raise
