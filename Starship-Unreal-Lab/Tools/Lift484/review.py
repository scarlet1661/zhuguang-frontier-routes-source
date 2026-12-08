"""Record the observed P14 outcome and the bounded lighting follow-up."""
import math,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Lift484'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha

def review():
    images=[]
    for h in (720,1080):
        out=E/f'visual/shipping/{h}';r=read(out/'status.json');p=read(out/'phase-108.json')['presentationMetrics']
        assert r['passed'] and r['pid'] is None and r['nativeWindows']==0 and p['passed'] and p['restored']
        for s in p['samples']:
            f=out/s['file'];images.append(dict(height=h,path=str(f),sha256=sha(f),candidate=s['candidate'],camera=s['camera'],rotation=s['rotation'],fov=s['fov']))
    b=L/'Content/Vessels/C03/bindings.json';point=(-770,-335,-22)
    lamps=[]
    for light in read(b)['scene']['lights']:
        distance=math.dist(point,light['position'])
        lamps.append(dict(id=light['id'],position=light['position'],distanceCm=distance,rangeCm=light['rangeCm'],outsideRange=distance>light['rangeCm']))
    assert len(lamps)==10 and all(x['outsideRange'] for x in lamps)
    write(E/'lighting-gap.json',dict(binding=str(b),sha256=sha(b),pointUECm=point,pointMeaning='deck-view look-at point on the lift work area, not a whole-surface coverage claim',lights=lamps,allOutsideRange=True,nearest=min(lamps,key=lambda x:x['distanceCm']),observation='Both baseline and candidate are nearly black at the deck-aligned work position. Existing ten lights do not directly reach this point. No exposure or material compensation applied.'))
    record=dict(task='MAIN484',candidate='candidate-p14-lift-material',candidateSHA256='77e78e4841d191939428c289e429d01d030c6c0520bc31591ad4bc17ffbd69e5',
        passed=False,directlyInspected=True,cpuPassed=True,nativePassed=True,renderHarnessPassed=True,fullVisualPassed=False,installed=False,
        groundView='PASS: carrying surface, light painted edging and grey carriage distinct at both resolutions; baseline geometry, support and shadows unchanged.',
        deckView='HOLD: both baseline and candidate nearly black. Cannot verify carrying surface, edging and carriage separation under installed lighting.',
        authorMaterialReworkRequired=False,engineeringGap='E484-01: left cargo transfer/lift work area lacks direct cabin-light coverage. First add bounded local work-light placement; do not relight whole ship, raise exposure or repaint P14.',
        resumeCondition='Receive a mountable work-light layout with clear light rays and mechanism/cargo clearance; engine calibrates and repeats only deck-state 720/1080 views. Ground comparisons are retained.',
        images=images,sourceReceipt=str(E/'native/assets.json'),lightingGap=str(E/'lighting-gap.json'),
        limits='Static poses use existing Cargo.Apply rig; no full cargo replay or manual walking claimed. Frozen author flags remain unchanged.',personalSaveAccessed=False)
    write(E/'isolated-visual-review.json',record)
    write(E/'originals-for-claude.json',dict(task='MAIN484',testOnly=True,normalBaseline=483,images=images,review=str(E/'isolated-visual-review.json')))
    write(L/'Docs/ArtContracts/ART-SHIP-C03-lift-material-main484-review.json',record)
    print(dict(cpu=True,native=True,ground=True,deck=False,nearest=record['lightingGap'],images=len(images),installed=False))

if __name__=='__main__':review()
