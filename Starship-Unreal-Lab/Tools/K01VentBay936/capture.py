"""Use Gemini's verified target-frame Shipping runner; preserve its checks at each resolution."""
from client import *
import argparse,importlib.util,inspect
def main():
    module_spec=importlib.util.spec_from_file_location('roof935_review',gem/'review_roof_935.py')
    review=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(review)
    shots=[129,131,132,134,136,137,139,141,143,145,146,147,148,149,151,154,157,160,165,169]
    for height in (720,1080):
        folder=out/'shipping'/str(height)
        selection=shots if height==720 else [137,149,169]
        args=argparse.Namespace(config=str(gem/'configs/mode2_hatch_louver.json'),shots=selection,yaw=None,pitch=None,fov=None,obs=str(obs),binary=None,bundle=str(gear.mount(out)),out=str(folder),mount_mode='auto',compare_baseline=False)
        capture=review.cmd_capture
        if height==1080:
            # The targeted runner pins viewport dimensions in the launch flags and assertion.
            src=inspect.getsource(capture)
            src=once(src,'"-ResX=1280"','"-ResX=1920"');src=once(src,'"-ResY=720"','"-ResY=1080"')
            src=once(src,'r["vpHeight"] == 720','r["vpHeight"] == 1080')
            namespace=dict(review.__dict__);exec(compile(src,str(gem/'review_roof_935.py'),'exec'),namespace);capture=namespace['cmd_capture']
        with art.background_scope(out,task='Capture fixed player eye with physical cover and sector drive'):
            capture(args)
        phase=review.read_json_auto(folder/'phase-110.json')
        samples={r['file']:r for r in phase['presentationMetrics']['samples']}
        base=review.read_json_auto(gem/'mode2_hatch_louver/phase-110.json')
        for ref in base['presentationMetrics']['samples']:
            if ref['file'] in samples:
                sample=samples[ref['file']]
                for k in ('rotation','camera','feet','fov','exposure','hatch'):assert ref[k]==sample[k],(k,ref[k],sample[k])
        assert samples['walk-149.png']['louvreDegrees']>14.45 and samples['walk-137.png']['louvreDegrees']<.01
        assert samples['walk-169.png']['louvreDegrees']<.01 and samples['walk-169.png']['hatch']==0
if __name__=='__main__':main()

