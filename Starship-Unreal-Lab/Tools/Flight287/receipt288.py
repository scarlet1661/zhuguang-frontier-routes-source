import hashlib, json, sys
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'World286'))
import normal_pixels
OUT=HERE.parents[1]/'Automation/Evidence/Dock288-20261101'
def read(path):return json.loads(path.read_bytes())
def main():
    normal=OUT/'normal'
    native=read(OUT/'native.json')
    assert native['passed'] and read(normal/'contents.json')['passed']
    static=read(normal/'static.json');exe=Path(static['exe'])
    with exe.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    assert not static['testOnly'] and static['version']==288
    views={}
    for view in ('external','cockpit'):
        r=read(OUT/f'shipping/{view}-1080-brake/shipping-1080.json');capture=Path(r['output'])
        assert r['passed'] and r['lockedView']==view and r['pid'] is None
        p=read(capture/'phase-36.json')
        checks={x['name']:x['pass'] for x in p['checks']}
        assert checks['astern interruption and recovery both exercised'] and checks['complete freight settlement after in-flight process reopen']
        security=read(capture/'security-after.json')
        assert security['readable'] and not security['uacEventCount'] and not security['firewallEvents']
        clip=read(OUT/f'visual/MAIN288-{view}-1080.json')
        with Image.open(OUT/f'visual/MAIN288-{view}-1080-window.webp') as im:assert im.n_frames>=55
        views[view]=dict(path=str(capture),frames=clip['reviewFrames'],seconds=clip['clipSeconds'],
            snapshot=clip['snapshot'],replayPhase35=r.get('replayedPhase35'),checks=len(checks))
    frames={}
    for size in (1080,720):
        r=read(normal/f'flight{size}.json')
        assert r['passed'] and r['sha256']==digest
        normal_pixels.main(normal,size)
        rows=read(normal/f'paired-pixels-{size}.json')['rows']
        assert len(rows)==19 and any(r['markers']>=2 for r in rows.values()) and any(r['atmosphere'] for r in rows.values())
        frames[str(size)]=dict(path=r['output'],opticalPairs=len(rows),phases=r['phases'])
    (normal/'visual-review.json').write_text(json.dumps(dict(task='MAIN288',passed=True,berthViewsAccepted=True,
        source=native['sourceSHA'],normalExecutableSHA=digest,views=views,normalClient=frames,
        scope='Docking and brake handoff. Fixed camera test and exact distribution EXE verified separately. Capture readback affects frame pacing.',
        remaining='Forward window loses the station during astern alignment. Distant fixed buoys remain visible. Early external charge-to-cruise briefly frames the ship from above.',
        priorInterrupted='One MAIN287 phase stopped on an unattributed OS authorization process. Its pictures are partial and excluded from acceptance.',
        personalSaveAccessed=False),ensure_ascii=False,indent=2),'utf8')
if __name__=='__main__':main()
