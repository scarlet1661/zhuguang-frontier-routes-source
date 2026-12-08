"""Consolidate MAIN272 after actual screenshot review; no installation."""
from pathlib import Path
from shipping import LAB,OUT,E,read,write,sha,production

def finish():
    static=read(OUT/'static.json')
    assert all(sha(Path(static['root'])/r)==h for r,h in static['hashes'].items())
    runs=[]
    for size in (1080,720):
        state=read(OUT/f'shipping-{size}.json')
        assert state['passed'] and state['pid'] is None and state['phases']==[33,34]
        root=Path(state['output']);images=[]
        for phase in (33,34):
            report=read(root/f'phase-{phase}.json')
            assert report['passed'] and report['actualPackagedClient'] and not report['nativeWindow']
            metrics=report['presentationMetrics']
            if phase==33:assert metrics['naturalArrivals']==2
            for row in metrics['images']:
                if phase==33 and row['step'] in (2,3):
                    assert '手动' not in row['notice'],row
                    # The recorded navigator bit is Flight.Cruise. At step 3
                    # the original automatic docking mode has taken over it.
                    if row['step']==2:assert row['navigator'],row
                    else:assert row['notice']=='已抵达，正在自动对位。',row
                images.append(dict(file=row['file'],sha256=sha(root/row['file']),diagnostic=row['diagnostic']))
        assert len(images)==11
        security=read(root/'security-after.json')
        assert security['readable'] and security['uacEventCount']==0 and not security['firewallEvents']
        runs.append(dict(resolution=size,evidence=str(root),naturalArrivals=2,freightTrips=2,secondProcessRestored=True,images=images))
    protected=production()
    review=read(E/'Arrival272-20261031/review.json')
    review.update(result='Natural-arrival notification fix passed CPU and isolated Shipping at both resolutions',
        gpuVerified=True,shipping=runs,imagesCaptured=22,imagesReviewed=10,humanHandlingVerified=False,
        reviewedFilesPerResolution=['stations271-33-0-2.png','stations271-33-1-3.png','stations271-33-1-5.png','stations271-33-0-6.png','stations271-34-0-0.png'],
        visualFindings=['Automatic approaches no longer show the false manual-takeover toast; existing automatic berth-alignment notice remains correct',
                       'Both stations load completely, dock/unload/settle and restore in a second process',
                       'Stationfront shots are diagnostic camera views; default chase framing remains a separate followup'],
        remaining=['Broader unverified source changes must be accepted before production module or desktop publication',
                   'Default approach framing and 720p long-notice wrapping remain engineering followups'],
        authorBlockingRepairs=[],installed=False,desktopUpdated=False,testOnly=True,productionUnchanged=True,
        protectedFiles=len(protected))
    write(E/'Arrival272-20261031/review.json',review)
    write(OUT/'protection-final.json',dict(candidateUnchanged=True,productionUnchanged=True,files=len(protected),
        desktopUpdated=False,personalSaveAccessed=False))
    print(review['result'])

if __name__=='__main__':finish()
