"""Retire only obsolete content-addressed browser transfers in the local workshop.
Keep the last published bank, its variants, all author files, and every page.
Only run after reviewing the updated bank. Abort if any controller changes.
"""
import base64, hashlib, json, re, sys, time, zlib, stat
from pathlib import Path
from isolate import LAB, OUT, store

SITE=LAB/'Builds'/'美术台'
P=re.compile(r'(?:varnish|kes-[a-z]+|haven|harvest|svalley|sstone|station|outbound)-([0-9a-f]{14})\.js')
control=('loft-bank.js','version.js','outbound.js','grainfeed.js','surface-frame.js')
def fixed(p):
    if not p.is_absolute() or p.parent!=SITE or p.resolve()!=p:raise ValueError(p)
    s=p.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or
        getattr(s,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT):raise ValueError(p)
    return s.st_ino,s.st_size,s.st_mtime_ns

def inspect(p,sha):
    s=p.read_bytes()
    if not s.startswith(b'window.putAsset(') or not s.endswith(b');'):return False
    name,h,blob=json.loads(b'['+s[16:-2]+b']')
    if not h.startswith(sha):raise ValueError(p.name)
    raw=base64.b64decode(blob,validate=True)
    if not p.name.startswith('varnish-'):raw=zlib.decompress(raw)
    if hashlib.sha256(raw).hexdigest()!=h:raise ValueError(p.name)
    return True

def controllers():
    keys=[p for p in SITE.iterdir() if p.suffix in ('.html','.js') and not P.fullmatch(p.name)]
    keys.extend((OUT/'lookout').glob('build-*.json'))
    return {p:(p.stat().st_ino,p.stat().st_size,p.stat().st_mtime_ns)for p in keys}

def census():
    if SITE.resolve()!=SITE:raise ValueError('not local')
    refs={}
    for p in SITE.iterdir():
        if p.suffix not in ('.html','.js') or P.fullmatch(p.name):continue
        fixed(p)
        refs[p.name]=p.read_text('utf8')
    for x in control:
        if '.js' not in refs[x]:raise ValueError(x)
    data=' '.join(refs.values())
    if not all(x in data for x in ('kes-hardware-','kes-tern-','kes-base-','varnish-','haven-','harvest-','svalley-','sstone-','station-')):
        raise ValueError('Unpublished bank')
    active=set(re.findall(r'[a-zA-Z0-9_-]+-[a-f0-9]{14}\.js',data))
    for k in active:
        if P.fullmatch(k):fixed(SITE/k)
    for b in (OUT/'lookout').glob('build-*.json'):
        active.update(n for n in re.findall(r'[a-zA-Z0-9_-]+-[a-f0-9]{14}\.js',b.read_text('utf8')) if P.fullmatch(n) and (SITE/n).is_file())
    return {p.name:list(fixed(p)) for p in SITE.glob('*.js')if P.fullmatch(p.name)and p.name not in active and
            time.time()-p.lstat().st_mtime>600},sorted(active)

def run(apply):
    if not __debug__:raise RuntimeError('checks required')
    book=OUT/'lookout/obsolete-workshop.json'
    signatures=controllers()
    plan,active=census()
    if not apply:
        for name in active:
            m=P.fullmatch(name)
            if m and not inspect(SITE/name,m.group(1)):raise ValueError(name)
        plan={n:a for n,a in plan.items() if inspect(SITE/n,P.fullmatch(n).group(1))}
        store(book,dict(active=active,items=plan))
        print('Verified live dependencies',len(active),'retirable',len(plan),sum(a[1]for a in plan.values()))
        return
    saved=json.loads(book.read_bytes())
    if saved['active']!=active:raise ValueError('Bank changed')
    removed=0
    for n,s in saved['items'].items():
        if not P.fullmatch(n) or plan.get(n)!=s:raise ValueError(n)
        p=SITE/n
        if not inspect(p,P.fullmatch(n).group(1)):raise ValueError(n)
        if list(fixed(p))!=s or controllers()!=signatures:raise ValueError(n)
        p.unlink()
        removed+=s[1]
    store(book.with_suffix('.retired.json'),dict(bytes=removed,attachments=len(saved['items']),live=active))
    print('Retired bytes',removed)
if __name__=='__main__':
    if sys.argv[1:] not in (['preview'],['apply']):raise ValueError('expected preview or apply')
    run(sys.argv[1]=='apply')
