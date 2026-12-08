"""Close the one bounded front-layer-reflection experiment with its negative visual result."""
import copy
from glass_probe import O,NAMES,check,read,write,ref

p=read(O/'720/phase-108.json');check(p)
rejected=[]
for name,mutate in (
    ('camera',lambda m:m['samples'][1].__setitem__('camera','changed')),
    ('exposure',lambda m:m['samples'][1].__setitem__('exposure',{'bias':2})),
    ('reflection-not-enabled',lambda m:m['samples'][1].__setitem__('frontLayerEnable',0)),
    ('not-restored',lambda m:m.__setitem__('restored',False))):
    q=copy.deepcopy(p);mutate(q['presentationMetrics'])
    try:check(q)
    except AssertionError:rejected.append(name)
    else:raise AssertionError(name)
write(O/'review.json',dict(mechanicalPassed=True,visualAccepted=False,directlyInspected=True,
    images=[ref(O/'720'/(n+'.png')) for n in NAMES],receipt=ref(O/'720/phase-108.json'),
    findings=['整船正常视距变化很小。','驾驶座出现明显模糊反光与重影，前窗可读性下降。'],
    decision='不启用 front-layer Lumen reflection override；不做1080p重复试验。',
    rejectedReceipts=rejected,productionMaterialsChanged=False,productionCodeChanged=False,
    isolatedTestOnly=True,ordinaryClientAcceptance=False,installed=False,clientExited=True))
print('Negative glass experiment recorded; no production adoption.')
