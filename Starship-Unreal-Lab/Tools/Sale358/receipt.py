"""Collect actual same-client sale branches; never infer a visual pass."""
import hashlib,json
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/Sale358'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),'utf8')
def main():
    plan=read(OUT/'normal-r2/plan.json');results={};images={}
    for h in (720,1080):
        for branch in ('split','whole'):
            p=OUT/f'shipping-r2/{h}/{branch}';s=read(p/'status.json')
            assert s['passed'] and s['pid'] is None and s['sha256']==plan['normalExecutableSHA']
            d=read(p/'phase-96.json')['presentationMetrics'];q=read(p/'phase-97.json')['presentationMetrics']
            assert d['finalState']==q['recoveredState']
            rows=[]
            for n,row in enumerate(d['samples']):
                rows.append(dict(file=row['file'],credits=row['credits'],hold=row['hold'],pending=row['pendingUnits'],
                    cargoBusy=row['busy'],quote=row['trade']['quote'],texts=[t['text'] for t in row['ui']['texts']]))
            arrival=d['arrival'];final=d['finalState']
            result=dict(port='relay',cycle=arrival['economy']['market']['cycle'],creditsBeforeTravel=d['creditsBeforeTravel'],
                arrivalCredits=arrival['credits'],travelCashDelta=arrival['credits']-d['creditsBeforeTravel'],
                proceeds=d['saleProceeds'],credits=final['credits'],hold=final['economy']['hold']['parts'],
                salesAdded=d['salesAdded'],summary=d['summary'],samples=rows,crossProcessStateEqual=True,
                ledger=final['economy']['ledger'])
            results[f'{h}/{branch}']=result
            for n,digest in read(p/'originals.json').items():
                assert sha(p/n)==digest;images[(p/n).relative_to(LAB).as_posix()]=digest
    for branch in ('split','whole'):
        a,b=results[f'720/{branch}'],results[f'1080/{branch}']
        for k in ('cycle','arrivalCredits','proceeds','credits','hold','salesAdded','summary','ledger'):assert a[k]==b[k],k
    write(OUT/'native-results.json',dict(task='MAIN358',normalExecutableSHA=plan['normalExecutableSHA'],branches=results,
        acceleratedSimulation=True,manualPilotingFeelVerified=False,personalSaveAccessed=False,osInput=False,nativeWindows=0))
    write(OUT/'originals-for-claude.json',dict(task='MAIN358',normalExecutableSHA=plan['normalExecutableSHA'],images=images,count=len(images),
        source='actual ordinary Shipping viewport, independent same-origin save branches, unedited originals'))
    print(json.dumps({k:{n:v[n] for n in ('cycle','arrivalCredits','proceeds','credits','salesAdded')} for k,v in results.items()},ensure_ascii=False))
if __name__=='__main__':main()
