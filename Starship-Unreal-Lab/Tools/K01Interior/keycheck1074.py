"""Require five real switches, valid seated controls and visible, reversible state changes."""
from accept1038 import take,sha,read,root
import json,numpy as np,sys
from PIL import Image
def verify(tag,zone):
    path,views,client,tests=take(tag,zone)
    def photo(name):
        with Image.open(path/(name+'.png')) as im:
            assert im.size==(1920,1080)
            return np.asarray(im.convert('RGB'),dtype=np.int16)
    # No direct setter in the fixture. Every actuation uses Runtime::Interact on the real aim.
    checks={}
    def must(id,ok):
        checks[id]=bool(ok)
        if not ok:print("FAIL",id)
    keys={"bed-hold":("BerthMinus",1.45),"bed-up0":("BerthPlus",0.),
          "desk-dimmer":("RouteMinus",0.),"desk-down":("RoutePage",1.18),"desk-bright":("RoutePlus",0.)}
    for frame,(target,mm) in keys.items():
        e=tests[frame]
        must(frame+' target',e['aimAt']==target)
        must(frame+' displacement',abs(e['keyMm']-mm)<.006)
    must("dead band",tests['desk-gap']['aimAt'] not in {x[0] for x in keys.values()})
    for name in ['desk-home','desk-hover','bed-return','cap-up','cap-back','seat-page']:
        must(name+' released',abs(tests[name]['keyMm'])<.004)
    wanted={'desk-home':4,'desk-down':14,'desk-hover':14,'desk-dimmer':13,'desk-bright':14,
            'desk-repeat':4,'cap-down':14,'cap-back':14,'cap-off':4,'seat-page':14,'seat-page-restore':4}
    for name,level in wanted.items():must(name+' state',tests[name]['display']==level)
    expected_levels=[4,3,2,1,0,1,2,3,4]
    frame_names=['bed-full','bed-hold']+['bed-dim%d'%i for i in range(3)]+['bed-up%d'%i for i in range(4)]
    must("dimmer steps",[tests[n]['readingStep'] for n in frame_names]==expected_levels)
    must("dimmer physical source",tests['bed-restored']['cd']>.001 and 0.054<tests['bed-low']['cd']/tests['bed-restored']['cd']<.066)
    must("seat to table", all(tests[key]['inSeat'] for key in ('seat-ready','seat-page','seat-warm','seat-stop','seat-page-restore')))
    must("standing",not tests['seat-risen']['inSeat'])
    for key in ('seat-warm','seat-stop'):
        must(key+' target',tests[key]['aimAt']=='mess_warmer')
    must('warmer toggled',tests['seat-warm']['warmEnabled']!=tests['seat-stove']['warmEnabled']==tests['seat-stop']['warmEnabled'])
    metrics={}
    for original,changed,restored,cut in [
        ('bed-full','bed-low','bed-restored',10),('desk-home','desk-hover','desk-repeat',18),
        ('cap-up','cap-down','cap-back',20),('seat-stove','seat-warm','seat-stop',12)]:
        x,y,z=map(photo,[original,changed,restored])
        delta=np.abs(x-y).max(axis=2)
        drift=np.abs(x-z).max(axis=2)
        pixels=(delta>cut)&(delta>drift+6)
        metrics[changed]=dict(difference=int(pixels.sum()),baselineDrift=int((drift>cut).sum()),
                              meanAbsDelta=round(float(delta.mean()),4),meanDrift=round(float(drift.mean()),4))
        must(changed+' visible',pixels.sum()>(4000 if changed.startswith('bed') else 300 if changed.startswith(('cap','desk')) else 9))
    mech=next((p/'plunger-sweep.json' for p in [root/zone] if (p/'plunger-sweep.json').exists()),None)
    if mech:
        details=read(mech)
        must('exact model',details['source']==sha(root/zone/read(root/zone/'changes.json')['model']))
        must('no fouling',len(details['items'])==5 and all(e['tests']==25 and e['near']>=5 and not e['hits'] for e in details['items'].values()))
    data=dict(phase=sha(path/'phase-108.json'),client=client,passed=all(checks.values()),checks=checks,screen=metrics)
    (path/'switches.json').write_text(json.dumps(data,indent=1))
    print('checks',sum(checks.values()),'of',len(checks),'visible',metrics)
    assert data['passed']
    return data
if __name__=='__main__':verify(sys.argv[1],sys.argv[2])
