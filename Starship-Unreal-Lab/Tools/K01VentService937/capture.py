from client import *
import argparse,importlib.util,inspect
def main():
    spec=importlib.util.spec_from_file_location('roof_review',gem/'review_roof_935.py')
    review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
    for h in (720,1080):
        folder=out/'shipping'/str(h)
        shots=sorted(set([137,149,192,244,266]+list(range(152,246,2)))) if h==720 else [149,192,244]
        args=argparse.Namespace(config=str(gem/'configs/mode2_hatch_louver.json'),shots=shots,yaw=None,pitch=None,fov=None,obs=str(obs),binary=None,bundle=str(gear.mount(out)),out=str(folder),mount_mode='auto',compare_baseline=False)
        fn=review.cmd_capture
        if h==1080:
            src=inspect.getsource(fn)
            for old,new in [('"-ResX=1280"','"-ResX=1920"'),('"-ResY=720"','"-ResY=1080"'),('r["vpHeight"] == 720','r["vpHeight"] == 1080')]:src=once(src,old,new)
            ns=dict(review.__dict__);exec(compile(src,str(gem/'review_roof_935.py'),'exec'),ns);fn=ns['cmd_capture']
        with art.background_scope(out,task='Film parked module, empty socket, relock and louvre proof from the original player eye'):fn(args)
        def byfile(p):
            return {r['file']:r for r in review.read_json_auto(p/'phase-110.json')['presentationMetrics']['samples']}
        samples=byfile(folder);baseline=byfile(previous/'shipping'/str(h))['walk-149.png']
        for r in samples.values():
            for k in ('camera','rotation','feet','fov','exposure'):assert r[k]==baseline[k],(h,k,r[k],baseline[k])
        a,e,b=[samples[f'walk-{i:03d}.png'] for i in (149,192,244)]
        assert a['oldVisible'] and not a['newVisible'] and a['louvreDegrees']>14.45
        assert not e['oldVisible'] and not e['newVisible'] and abs(e['disconnectYaw']-90)<.05 and e['louvreDegrees']<.01
        assert b['spareSeated'] and b['newVisible'] and not b['oldVisible'] and abs(a['oldZ']-b['newZ'])<.005
        assert abs(a['thumbY']-e['thumbY']-3.8)<.005 and abs(a['thumbY']-b['thumbY'])<.005
        assert abs(b['disconnectYaw'])<.01 and b['louvreDegrees']>14.45
        if h==720:assert samples['walk-266.png']['hatch']==0 and samples['walk-266.png']['louvreDegrees']<.01
if __name__=='__main__':main()
