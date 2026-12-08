"""Read-only frozen package check and engineering handoff. Work dirs never become deliveries."""
import argparse, json, os, re, stat, sys, tempfile
from pathlib import Path
from builds import LAB, OUT, digest, load, write
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
REG=LAB/'Automation/ArtHandoffs'
def guarded(p,base):
    base=base.absolute()
    if not p.absolute().is_relative_to(base) or p.resolve()!=p.absolute():raise ValueError('outside package or linked path')
    return p
def files(p):
    actual=set()
    for here,dirs,names in os.walk(p,followlinks=False):
        for n in dirs+names:
            obj=Path(here)/n
            if obj.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:raise ValueError('linked input')
        actual.update((Path(here)/n).relative_to(p).as_posix() for n in names)
    return actual
def verify(p,h,base=ART):
    guarded(p,base)
    if len(p.relative_to(base).parts)!=2 or not p.name.startswith(('staging','candidate','prep-')):raise ValueError('not a delivery directory')
    sums=next((x for x in [p/'SHA256SUMS',p/'SHA256SUMS.txt'] if x.is_file()),None)
    if not sums or digest(guarded(sums,p))!=h:raise ValueError('wrong or missing manifest identity')
    entries={};seen=set()
    for line in sums.read_text('utf-8-sig').splitlines():
        m=re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?(.+)',line)
        if not m:raise ValueError('unrecognized manifest row')
        name=m[2].replace('\\','/'); obj=Path(name)
        if obj.is_absolute() or obj.drive or '..' in obj.parts or ':' in name or name.casefold() in seen:raise ValueError('unsafe or duplicate manifest name')
        seen.add(name.casefold());entries[name]=m[1].lower()
    if files(p)!=set(entries)|{sums.name}:raise ValueError('missing or unexpected files')
    for n,d in entries.items():
        if digest(guarded(p/n,p))!=d:raise ValueError('content differs: '+n)
    return entries
def delta(new,old):
    return {k:sorted(v) for k,v in dict(added=new.keys()-old.keys(),removed=old.keys()-new.keys(),changed=[n for n in new.keys()&old.keys() if new[n]!=old[n]],reused=[n for n in new.keys()&old.keys() if new[n]==old[n]]).items()}
def record(p,h,previous=None,receipt=None):
    entries=verify(p,h); row=dict(asset=p.parent.name,package=str(p),manifest=h,total=len(entries)+1,status='frozen-verified',scope='包完整，不代表已接入或实机通过',installed=None)
    if previous:
        old=guarded(previous,REG);r=load(old);prior=verify(Path(r['package']),r['manifest'])
        if row['asset']!=r['asset']:raise ValueError('unrelated predecessor')
        row.update(previous=r['manifest'],delta=delta(entries,prior))
    dst=REG/(p.parent.name+'--'+p.name+'.json')
    if dst.exists():
        prior=load(dst)
        if prior['manifest']!=h:raise ValueError('frozen package changed: open a new revision')
        row=dict(prior,**row)
        if prior.get('receipt') and not receipt:receipt=Path(prior['receipt'])
    if receipt:
        receipt=guarded(receipt,LAB/'Docs/ArtContracts');r=load(receipt)
        assert r['packageSha256sums']==h and r['status'] and r['allowedNext']
        row.update(status='engineering-receipt',scope=r['status'],nextMajor=r['allowedNext'],blocking=r.get('blockingAuthorRepairs',[]),receipt=str(receipt),receiptSha=digest(receipt))
    write(dst,row);return dst
def catalog():
    rows=[]
    for rec in sorted(REG.glob('*.json')):
        r=load(rec);rows.append(dict(asset=r['asset'],package=Path(r['package']).name,status=r['status'],sha=r['manifest'],source=str(rec)))
    active=ART/'ART-FLIGHT-02-cockpit-motion-v1'
    deliveries=sorted(x.name for x in active.glob('staging*') if x.is_dir())
    return dict(verified=rows,flight02=dict(discovered=deliveries,status='discovered-not-verified' if deliveries else 'work-in-progress',next='先审低机位/刹停等关键帧，阻断小修后完成连续双视角动感样片；已渲染的合格层不重做。'))
def test():
    with tempfile.TemporaryDirectory() as d:
        b=Path(d).resolve();p=b/'test/staging-p0';p.mkdir(parents=True);f=p/'a';f.write_text('ok');s=p/'SHA256SUMS';s.write_text(digest(f)+'  a\n');h=digest(s)
        assert verify(p,h,b);f.write_text('bad')
        try:verify(p,h,b)
        except ValueError:pass
        else:raise AssertionError('changed payload passed')
        f.write_text('ok');(p/'extra').touch()
        try:verify(p,h,b)
        except ValueError:pass
        else:raise AssertionError('extra file passed')
    asset=ART/'ART-GP-006-NPC-engineer-v1'
    a=record(asset/'staging-p1-r2','98739bfbe7c6e3485c3604f408bf32494345d956b2b52adcd98ba91b8694ea4f')
    b=record(asset/'staging-p1-r3','8623baf2cf7caa3acdebdff06da8b842069bb7452468524ada6901b07a3c5364',a)
    diff=load(b)['delta']
    assert all(f'fbx/SK_Engineer_LOD{k}.fbx' in diff['changed'] for k in (0,1,2))
    assert all(f'fbx/engineer_{k}.fbx' in diff['reused'] for k in ('idle','walk','wait'))
    w=record(ART/'ART-WORLD-03-mining-surroundings-v1/candidate-p1-terrain-r2','15645308bf5681717b2bcbd5cd575b2a95f1418b4edbe46f2bcb8fe76aa18916',receipt=LAB/'Docs/ArtContracts/ART-WORLD-03-candidate-r2-main281-review.json')
    assert load(w)['total']==82 and load(b)['installed'] is None
    write(OUT/'handoff-check.json',dict(passed=True,realPackages=[str(a),str(b),str(w)],deltaCounts={k:len(v) for k,v in diff.items()},tamperRejected=True,extraRejected=True,catalog=catalog()))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('action',choices=['check','receive','list']);a.add_argument('--package',type=Path);a.add_argument('--sha');a.add_argument('--previous',type=Path);a.add_argument('--receipt',type=Path);o=a.parse_args()
    if o.action=='check':test()
    elif o.action=='list':print(json.dumps(catalog(),ensure_ascii=False,indent=2))
    else:
        print(record(o.package.absolute(),o.sha,o.previous.absolute() if o.previous else None,o.receipt.absolute() if o.receipt else None))
        from start import refresh
        refresh()
