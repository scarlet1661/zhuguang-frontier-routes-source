"""Reuse the proven MAIN937 Shipping binary; mount only the fixed inner tray."""
import argparse,importlib.util,inspect,shutil,sys
from pathlib import Path
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here.parent))
from K01RoofService935.client import art,game,gear
out=art.EVIDENCE/here.name
prior=art.EVIDENCE/'K01VentService937'
review_tool=art.LAB.parent/'交付包/Antigravity-逐光美术/MAIN935-机顶检修口改向与指定帧复看'
def stage():
    with art.background_scope(out,task='Native import and reopen the decorated 937 tray'):
        gear.base.client.stage_rows(game.read(out/'model/manifest.json')['parts'],out/'model',out,gear.mount(prior),'z'*101+'K01VentTrim938_100_P',canopy=True)
def capture():
    spec=importlib.util.spec_from_file_location('roof_review',review_tool/'review_roof_935.py')
    review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
    for height,shots in [(720,[137,149,192,244,266]),(1080,[149])]:
        folder=out/'shipping'/str(height)
        args=argparse.Namespace(config=str(review_tool/'configs/mode2_hatch_louver.json'),shots=shots,yaw=None,pitch=None,fov=None,obs=str(prior/'observer'),binary=None,bundle=str(gear.mount(out)),out=str(folder),mount_mode='auto',compare_baseline=False)
        fn=review.cmd_capture
        if height==1080:
            code=inspect.getsource(fn)
            for old,new in [('"-ResX=1280"','"-ResX=1920"'),('"-ResY=720"','"-ResY=1080"'),('r["vpHeight"] == 720','r["vpHeight"] == 1080')]:
                assert code.count(old)==1
                code=code.replace(old,new)
            ns=dict(review.__dict__);exec(compile(code,str(review_tool/'review_roof_935.py'),'exec'),ns);fn=ns['cmd_capture']
        with art.background_scope(out,task='Capture the prior player eye and compare registered module exchange states'):
            fn(args)
        def byfile(d):
            return {r['file']:r for r in review.read_json_auto(d/'phase-110.json')['presentationMetrics']['samples']}
        old=byfile(prior/'shipping'/str(height));new=byfile(folder)
        for name,sample in new.items():
            for k in ('camera','rotation','feet','fov','exposure','hatch','louvreDegrees','spareSeated','oldVisible','newVisible','disconnectYaw','thumbY'):
                assert sample[k]==old[name][k],(height,name,k)
def playable():
    receipt=game.read(prior/'playable.json');pack=gear.mount(out);binary=prior/'observer'/game.read(prior/'observer/build.json')['binary']
    evidence=game.read(out/'shipping/720/capture_summary.json')
    assert game.digest(binary)==evidence['binarySha256']==receipt['binarySha256'] and evidence['bundleManifestSha256']==game.digest(pack/'files.json')
    art.prepare_playable(binary,output=out,build_name='K01-VentTrim938-'+pack.parent.name,release_manifest=art.NORMAL/'static.json',overlay=pack,shipping_symbols=Path(receipt['executable']).with_suffix('.pdb'))
    data=game.read(out/'playable.json');launcher=Path(data['workingDirectory'])/'逐光.exe'
    if not launcher.exists():shutil.copy2(receipt['launcher'],launcher)
    game.write(out/'playable.json',dict(data,launcher=str(launcher),installedOnDesktop=False))
if __name__=='__main__':
    gear.base.setup()
    for action in sys.argv[1:]:{'stage':stage,'capture':capture,'playable':playable}[action]()

