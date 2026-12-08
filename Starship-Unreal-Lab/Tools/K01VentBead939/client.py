"""One mesh overlay on MAIN938; keep the same player and service interaction binary."""
import argparse,importlib.util,inspect,sys,shutil
from pathlib import Path
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01RoofService935.client import art,game,gear
from K01VentTrim938.client import review_tool
out=art.EVIDENCE/here.name
prior=art.EVIDENCE/'K01VentTrim938'
observer=art.EVIDENCE/'K01VentService937/observer'
def stage():
    with art.background_scope(out,task='Import, reopen and cook only the stamped tray mesh'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,gear.mount(prior),'z'*102+'K01VentBead939_101_P',canopy=True)
def capture():
    spec=importlib.util.spec_from_file_location('roof_review',review_tool/'review_roof_935.py')
    review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
    for height in (720,1080):
        folder=out/'shipping'/str(height)
        args=argparse.Namespace(config=str(review_tool/'configs/mode2_hatch_louver.json'),shots=[149],yaw=None,pitch=None,fov=None,obs=str(observer),binary=None,bundle=str(gear.mount(out)),out=str(folder),mount_mode='auto',compare_baseline=False)
        fn=review.cmd_capture
        if height==1080:
            code=inspect.getsource(fn)
            for s,t in [('"-ResX=1280"','"-ResX=1920"'),('"-ResY=720"','"-ResY=1080"'),('r["vpHeight"] == 720','r["vpHeight"] == 1080')]:
                assert code.count(s)==1;code=code.replace(s,t)
            ns=dict(review.__dict__);exec(compile(code,str(review_tool/'review_roof_935.py'),'exec'),ns);fn=ns['cmd_capture']
        with art.background_scope(out,task='Same open-hatch player eye at both native resolutions'):fn(args)
        def sample(root):
            phase=review.read_json_auto(root/'shipping'/str(height)/'phase-110.json')
            return next(r for r in phase['presentationMetrics']['samples'] if r['file']=='walk-149.png')
        before,after=sample(prior),sample(out)
        for k in ('camera','rotation','feet','fov','exposure','hatch','louvreDegrees','oldVisible','newVisible'):
            assert before[k]==after[k],k
def playable():
    receipt=game.read(prior/'playable.json');pack=gear.mount(out);binary=observer/game.read(observer/'build.json')['binary']
    for height in (720,1080):
        check=game.read(out/'shipping'/str(height)/'capture_summary.json')
        assert game.digest(binary)==check['binarySha256']==receipt['binarySha256']
        assert check['bundleManifestSha256']==game.digest(pack/'files.json')
    art.prepare_playable(binary,output=out,build_name='K01-VentBead939-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(receipt['executable']).with_suffix('.pdb'))
    data=game.read(out/'playable.json');launcher=Path(data['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(receipt['launcher'],launcher)
    game.write(out/'playable.json',dict(data,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for action in sys.argv[1:]:{'stage':stage,'capture':capture,'playable':playable}[action]()

