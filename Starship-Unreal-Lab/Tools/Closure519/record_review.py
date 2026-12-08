from common import *
O=E/'normal-r1'
images={str(E/'terminal/shipping'/str(h)/(s+'.png')):sha(E/'terminal/shipping'/str(h)/(s+'.png')) for h in (720,1080) for s in STATES}
write(E/'ordinary-visual-observations.json',dict(passed=True,directlyInspected=True,sha256=read(O/'plan.json')['normalExecutableSHA'],benefitAtNormalDistance=True,images=images,
    findings=[
        '720/1080 approach: broad bright hangar surface behind three instruments is replaced by the intended dark bulkhead; console, seat and screens stay clear.',
        '720/1080 seated: large bright lower patches beside centre instrument are closed; glazing above the brow retains the hangar view.',
        '720/1080 seated +/-30 degrees: no visible new screen/glass obstruction, protruding panel or overlap in these sampled orientations.',
        'Approach still shows narrow bright lower/right edge gaps and some upper strips. These were already open in the baseline, not fully closed by P23. Not a watertight cabin claim.',
        'Surface remains dark under current lighting, consistent with surrounding lower structure. No exposure, source light, old material or texture edits.',
        'Temporal notification expires between seated before/after; no pixel-identical screen/UI claim.'
    ], limitations=['Fixed observers and native geometry review, not continuous manual walking or an all-angle proof.','No performance benchmark; 92 triangles/one component, zero new material/texture/collision.','Cabin lighting and small connection gaps remain stage-one followup; whole long-term goal remains active.'],
    acceptance='Accept P23 as an additive visual improvement; retain explicit residual gap work rather than rejecting unchanged protected assets.'))
print('12 ordinary originals directly reviewed and indexed.')
