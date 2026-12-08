"""Use the previous Shipping interaction unchanged with the three detailed mechanical assemblies."""
from pathlib import Path
import argparse,importlib.util,inspect,shutil,sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01RoofService935.client import art,game,gear
from K01VentTrim938.client import review_tool
out=art.EVIDENCE/here.name
prior=art.EVIDENCE/'K01VentBead939'
observer=art.EVIDENCE/'K01VentService937/observer'

def stage():
    assert not any(game.read(out/'fit.json')['maxIntersections'].values())
    rows=game.read(out/'model/manifest.json')['parts']
    parent=gear.mount(prior);layer='z'*103+'K01VentDetail940_102_P'
    delta=out/'r2-inputs.json'
    if delta.is_file():
        checked=game.read(delta)
        assert set(checked['verifiedCornerIdentical'])==set(rows)-set(checked['changed'])
        rows={k:rows[k] for k in checked['changed']}
        parent=Path(checked['mount']);layer='z'*104+'K01VentDetail940b_103_P'
    with art.background_scope(out,task='Import and reopen the changed hatch service meshes'):
        gear.base.client.stage_rows(rows,out/'model',out,parent,layer,canopy=True)

def capture():
    spec=importlib.util.spec_from_file_location('roof_review',review_tool/'review_roof_935.py')
    review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
    for h,shots in [(720,sorted(set(range(130,267,2))|{137,149})),(1080,[137,149,177,192,244])]:
        folder=out/'shipping'/str(h)
        args=argparse.Namespace(config=str(review_tool/'configs/mode2_hatch_louver.json'),shots=shots,yaw=None,pitch=None,fov=None,obs=str(observer),binary=None,bundle=str(gear.mount(out)),out=str(folder),mount_mode='auto',compare_baseline=False)
        fn=review.cmd_capture
        if h==1080:
            src=inspect.getsource(fn)
            for old,new in [('"-ResX=1280"','"-ResX=1920"'),('"-ResY=720"','"-ResY=1080"'),('r["vpHeight"] == 720','r["vpHeight"] == 1080')]:
                assert src.count(old)==1;src=src.replace(old,new)
            ns=dict(review.__dict__);exec(compile(src,str(review_tool/'review_roof_935.py'),'exec'),ns);fn=ns['cmd_capture']
        with art.background_scope(out,task='Capture hatch unlock, opening, drive test and module removal and replacement'):fn(args)
        def samples(p):
            return {v['file']:v for v in review.read_json_auto(p/'phase-110.json')['presentationMetrics']['samples']}
        before=samples(prior/'shipping'/str(h))['walk-149.png']
        states=samples(folder)
        for v in states.values():
            for k in ('camera','rotation','feet','fov','exposure'):assert before[k]==v[k],(k,v)
        a,b,c=[states['walk-%03d.png'%i] for i in (149,192,244)]
        assert a['oldVisible'] and not b['oldVisible'] and not b['newVisible'] and c['newVisible'] and c['spareSeated']
        assert a['louvreDegrees']>14.45 and b['louvreDegrees']<.01 and c['louvreDegrees']>14.45
        assert abs(a['thumbY']-b['thumbY']-3.8)<.01 and abs(a['oldZ']-c['newZ'])<.01
        assert 0<states['walk-137.png']['hatch']<1 and (h!=720 or states['walk-266.png']['hatch']==0)
def playable():
    old=game.read(prior/'playable.json');pack=gear.mount(out);exe=observer/game.read(observer/'build.json')['binary']
    for h in (720,1080):
        cap=game.read(out/'shipping'/str(h)/'capture_summary.json')
        assert cap['binarySha256']==old['binarySha256']==game.digest(exe) and cap['bundleManifestSha256']==game.digest(pack/'files.json')
    art.prepare_playable(exe,output=out,build_name='K01-VentDetail940-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(old['executable']).with_suffix('.pdb'))
    r=game.read(out/'playable.json');launcher=Path(r['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(old['launcher'],launcher)
    game.write(out/'playable.json',dict(r,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for op in sys.argv[1:]:{'stage':stage,'capture':capture,'playable':playable}[op]()

