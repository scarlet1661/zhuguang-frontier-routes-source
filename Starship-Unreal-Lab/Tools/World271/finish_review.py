"""Consolidate observed MAIN271 evidence; never installs the test-only package."""
import json
from pathlib import Path
from shipping import LAB, OUT, E, read, write, sha, production

def main():
    static=read(OUT/'static.json')
    assert all(sha(Path(static['root'])/r)==h for r,h in static['hashes'].items())
    protected=production()
    runs=[]
    for size in (1080,720):
        state=read(OUT/f'shipping-{size}.json')
        assert state['passed'] and state['pid'] is None and state['phases']==[33,34]
        root=Path(state['output'])
        images=[]
        for phase in (33,34):
            report=read(root/f'phase-{phase}.json')
            assert report['passed'] and report['actualPackagedClient'] and not report['nativeWindow']
            for row in report['presentationMetrics']['images']:
                images.append(dict(file=row['file'],sha256=sha(root/row['file']),diagnostic=row['diagnostic']))
        assert len(images)==11
        security=read(root/'security-after.json')
        assert security['readable'] and security['uacEventCount']==0 and not security['firewallEvents']
        runs.append(dict(resolution=size,evidence=str(root),images=images,freightTrips=2,secondProcessRestored=True))
    visual=dict(task='MAIN271',result='station lifecycle and captured station views accepted; broader release held',
        verified=runs,actualPlayerViewport=True,humanHandlingVerified=False,
        stationFindings=['Both station signs legible at 1080p/720p in diagnostic front views',
            'No missing complete group at sampled approach/berth/unload/reopen states; native contacts 104/128 active',
            'Full stationfront views are diagnostic camera positions, not default player orbit'],
        engineeringFollowup=[dict(id='E271-01',finding='Natural stellar completion incorrectly displays manual takeover notice during automatic local approach',owner='Codex'),
            dict(id='E271-02',finding='Default view remains ship-forward; candidate enabled just before a static capture is insufficient evidence of chase-camera movement',owner='Codex'),
            dict(id='E271-03',finding='720p notice can wrap CR and action text; readable but needs layout followup',owner='Codex')],
        authorBlockingRepairs=[],installed=False,desktopUpdated=False,testOnly=True,
        protectedFiles=len(protected),productionUnchanged=True,
        cleanupGiB=read(OUT/'cleanup.json')['GiB']+read(E/'Stations271-20261031/cleanup.json')['GiB'])
    write(OUT/'visual-review.json',visual)
    review=read(E/'Stations271-20261031/review.json')
    review.update(result='CPU and isolated Shipping station lifecycle accepted; release followup required',
        shipping=dict(buildPassed=True,staticPassed=True,cookedContacts=232,verified=[r['evidence'] for r in runs],
                      visualReview=str(OUT/'visual-review.json'),imagesReviewed=22,secondProcessReopen=True),
        gpuVerified=True,productionUnchanged=True,
        pending=['E271-01 natural-arrival manual notice / event classification',
                 'Default approach camera and 720p notice layout followup',
                 'Production enablement, broader changed-feature acceptance and validated publication'])
    write(E/'Stations271-20261031/review.json',review)
    write(OUT/'protection-final.json',dict(candidateUnchanged=True,productionUnchanged=True,files=len(protected),
        candidate=str(static['root']),desktopUpdated=False,personalSaveAccessed=False))
    print(json.dumps(dict(result=review['result'],images=22,productionUnchanged=True,cleanupGiB=visual['cleanupGiB'])))

if __name__=='__main__':main()
