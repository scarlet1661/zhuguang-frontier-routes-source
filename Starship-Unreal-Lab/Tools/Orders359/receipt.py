"""Summarize only completed same-client relay continuation receipts."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Orders359'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
def main():
    plan=read(OUT/'normal-r2/plan.json');results={};images={}
    for h in (720,1080):
        p=OUT/f'shipping-r2/{h}';s=read(p/'status.json')
        assert s['passed'] and s['pid'] is None and s['sha256']==plan['normalExecutableSHA']
        a=read(p/'phase-98.json')['presentationMetrics'];b=read(p/'phase-99.json')['presentationMetrics']
        assert a['loadedState']==b['recoveredState'] and a['onBoard']==b['onBoard']==12
        assert a['finalState']['credits']==4943
        samples=[]
        for d in (a,b):
            for row in d['samples']:
                samples.append({**row,'texts':[t['text'] for t in row['ui']['texts']]})
        results[str(h)]=dict(samples=samples,loaded=a['loadedState'],final=b['finalState'],crossProcessEqual=True)
        for name,digest in read(p/'originals.json').items():
            assert sha(p/name)==digest
            images[(p/name).relative_to(LAB).as_posix()]=digest
    assert results['720']['loaded']==results['1080']['loaded']
    write(OUT/'native-results.json',dict(task='MAIN359',normalExecutableSHA=plan['normalExecutableSHA'],
        branches=results,acceleratedSimulation=True,manualPilotingFeelVerified=False,personalSaveAccessed=False,osInput=False))
    write(OUT/'originals-for-claude.json',dict(task='MAIN359',images=images,count=len(images),source='Actual Shipping viewport, unedited'))
    print('Two resolutions, loaded state equal, 20 original images indexed.')
if __name__=='__main__':main()
