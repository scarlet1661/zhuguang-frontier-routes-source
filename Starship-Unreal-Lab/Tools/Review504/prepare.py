import json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
E=L/'Automation/Evidence/Review504';H=L/'Automation/Work/Release382Assets'

def main():
    assert not (E/'integration.json').exists();rows=[]
    def save(p,data):
        q=E/'before'/p.relative_to(L);assert not q.exists();q.parent.mkdir(parents=True,exist_ok=True)
        if p.exists():shutil.copy2(p,q)
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        rows.append(dict(path=p.relative_to(L).as_posix(),before=sha(q) if q.exists() else None,after=sha(p)))
    a=read(E/'native/assets.json');assert a['passed'];assets=read(L/'Automation/Evidence/Review502/asset-integration.json')
    for n,h in a['assets'].items():
        assert sha(H/n)==h and not (L/n).exists();save(L/n,(H/n).read_bytes());assets['assets'][n]=h
    p=L/'Content/Industrial495/Data/assembly.json';d=read(p);before=json.loads(json.dumps(d))
    for r in d['pieces']:
        if r['id'] in ('industrial_exchange/interior/p03','industrial_exchange/interior/p04'):
            assert '/SM_W06_Prop_' in r['asset'];r['asset']=r['asset'].replace('/SM_W06_Prop_','/SM_W06I_Prop_')
    assert [r for r,z in zip(d['pieces'],before['pieces']) if r!=z] and sum(r!=z for r,z in zip(d['pieces'],before['pieces']))==2
    save(p,json.dumps(d,ensure_ascii=False,indent=2).encode());assets['data'][p.relative_to(L).as_posix()]=sha(p);write(E/'asset-integration.json',assets)
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerHall501Audit.inl';b=p.read_text('utf8');key='Map Hall501(AWayfarerGameRuntime& R,AWayfarerCharacter& Pilot){';assert b.count(key)==1
    b=Path(__file__).with_name('equipment.inl').read_text('utf8')+'\n'+b.replace(key,key+'\n if(FParse::Param(FCommandLine::Get(),TEXT("WayfarerEquipment504")))return Equipment504(R,Pilot);');save(p,b.encode())
    p=L/'Tools/UI298/release.py';b=p.read_text('utf8');key="'Review502/asset-integration.json' if version>=502 else";assert b.count(key)==1;save(p,b.replace(key,"'Review504/asset-integration.json' if version>=504 else "+key).encode())
    p=L/'Tools/Session370/capture.py';b=p.read_text('utf8')
    b=b.replace('in (501,502)','in (501,502,504)').replace("if version in (501,502,504):return", "if version==504:return ['-WayfarerDisplay494','-WayfarerHall501','-WayfarerEquipment504']\n    if version in (501,502):return")
    b=b.replace("(1 if phase==108 else 3 if r.get('baseVersion')==502 else 2)","(1 if phase==108 else 4 if r.get('baseVersion')==504 else 3 if r.get('baseVersion')==502 else 2)")
    b=b.replace("assert p['noTransactions'] and p['fixedObservers']","assert p['noTransactions'] and p['fixedObservers']\n                if r.get('baseVersion')==504: assert p['comparisonOnly'] and p['lodsRestored']")
    b=b.replace('normal_roots = {',"normal_roots = {\n            (LAB/'Automation/Evidence/Review504/normal').resolve(): (504, 'Review504'),")
    b=b.replace('(494,497,498,499,501,502)','(494,497,498,499,501,502,504)').replace('(497,498,499,501,502)','(497,498,499,501,502,504)');save(p,b.encode())
    p=L/'Tools/Workflow/plan.py';b=p.read_text('utf8');allow={r['path'].lower():r['after'] for r in rows if r['path'].endswith(('.uasset','assembly.json'))};key="    if '/config/' in '/'+path: return 'core'";assert b.count(key)==1
    save(p,b.replace(key,"    equipment504="+repr(allow)+"\n    if path in equipment504 and (LAB/str(name)).is_file() and digest(LAB/str(name))==equipment504[path]: return 'visual'\n"+key).encode())
    write(E/'integration.json',dict(task='MAIN504',files=rows,installed=False,scope='Two private equipment meshes with three LODs; assembly asset paths only. Read-only observer added. No new materials, textures, lights, collision, gameplay or saves.'))
    print('MAIN504 candidate prepared; desktop MAIN502 unchanged pending visual acceptance.')
if __name__=='__main__':main()
