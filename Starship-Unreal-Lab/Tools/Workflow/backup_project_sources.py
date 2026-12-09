"""Export project-only source history and add the current editable source tree."""
import os,sys,re,subprocess as sp,hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[3]
S=R/'.cache/zg-source-backup'
S.mkdir(parents=True,exist_ok=True)
repo=S/'source.git'
def git(*args,root=False,**kwargs):
    return sp.run(['git',*(() if root else ('--git-dir='+str(repo),)),*args],cwd=R,check=True,stdout=sp.PIPE,**kwargs).stdout
git('init','--bare','-q',str(repo),root=True)
REMOTE='https://github.com/scarlet1661/zhuguang-frontier-routes-source.git'
publish='--push' in sys.argv[1:]
if publish:
    # Preserve the remote checkpoint when the local backup cache has been removed.
    remote_heads=git('ls-remote','--heads',REMOTE,'refs/heads/main')
    if remote_heads:
        git('fetch','--quiet',REMOTE,'refs/heads/main:refs/remotes/backup/main')
        git('update-ref','refs/heads/main',git('rev-parse','refs/remotes/backup/main').strip().decode())
bases={
'Starship-Unreal-Lab':['Plugins/WayfarerRuntime/Source','Plugins/WayfarerRuntime/Config','Config','Server','Tools','Docs','SourceData'],
'Starship-Interior':['scripts','src','scenes','script_templates','feature_profiles','docs','tools','collaboration','artifacts/gameplay-art'],
'Starship-Unity-Lab':['Assets','Packages','ProjectSettings','Tools','Docs']}
exts=set('cpp h hpp c cs inl gd gdshader tscn csproj sln py ps1 psd1 psm1 sh bat cmd js cjs mjs ts css html sql ini cfg toml uplugin uproject godot asmdef asmref md yml yaml usf ush'.split())
skip={'artifacts','build','builds','binaries','obj','bin','logs','node_modules','private','saved','savedgames','saves','backups','__pycache__','.git','.local-secrets','fixtures-private','site-packages','verification','evidence','thirdparty','third_party','vendor','local-secrets','credentials','playerdata','userconfig','drafts','submissions','orders','workrelay','userdata'}
unsafe=re.compile(r'(^|[-_.])(credentials?|secrets?|passwords?|tokens?|private[-_]?key|access[-_]?key|auth[-_]?cache)([-_.]|$)',re.I)
def allowed(path):
    a=path.split('/');name=a[-1];ext=name.rpartition('.')[2].lower()
    if a[:2]==['Starship-Interior','artifacts'] and len(a)>3 and a[2]=='gameplay-art':
        return ext in ('py','gd','ps1','js','cs','cpp','h','sh') and not any(x.lower() in skip for x in a[2:]) and not unsafe.search(name)
    if len(a)<2 or a[0] not in bases or any(x.lower() in skip for x in a) or unsafe.search(name):return False
    if len(a)==2:return name in ('AGENTS.md','CLAUDE.md','README.md','.gitignore','project.godot') or ext=='uproject' or path=='Starship-Unreal-Lab/opencode.json'
    if not any(path.startswith(a[0]+'/'+b+'/') for b in bases[a[0]]) and not path.endswith('/WayfarerRuntime.uplugin'):return False
    if a[1]=='artifacts':return ext in ('py','gd','ps1','js','cs','cpp','h','sh')
    if ext=='json':
        return name in ('manifest.json','packages-lock.json','package.json','tsconfig.json') or (a[1] in ('SourceData','Config') and len(a)<=4)
    return ext in exts
# Enumerate historical names too, so renames and deleted code survive in the remote history.
hist=sp.check_output(['git','log','--all','--format=','--name-only','--no-renames','-z','--',*bases],cwd=R)
historical={s.decode('utf8').lstrip('\n') for s in hist.split(b'\0') if s.strip()}
specs={p for p in historical if allowed(p)}
current=set()
for base,subs in bases.items():
    for p in (R/base).iterdir():
        if p.is_file() and allowed(p.relative_to(R).as_posix()):current.add(p.relative_to(R).as_posix())
    for sub in subs+(['Plugins/WayfarerRuntime'] if base=='Starship-Unreal-Lab' else []):
        for dr,ds,fs in os.walk(R/base/sub):
            ds[:]=[d for d in ds if d.lower() not in skip and not (Path(dr)/d).is_symlink()]
            for n in fs:
                p=Path(dr)/n;rel=p.relative_to(R).as_posix()
                if allowed(rel) and not p.is_symlink() and p.stat().st_size<16*1024**2:current.add(rel)
# Rewrite only selected trees from the mixed workspace; the source repository is read-only.
refs=git('for-each-ref','--format=%(refname)','refs/heads',root=True).decode().splitlines()
commits=git('rev-list','--topo-order','--reverse',*refs,root=True).decode().splitlines()
# Filter tree objects recursively; unchanged subtrees are visited just once.
treecache={};mapped={};trees={}
ancestor_heads=set()
for path in specs:
    parts=path.split('/')
    ancestor_heads.update('/'.join(parts[:i]) for i in range(1,len(parts)))
# Keep timestamps, author attribution and messages of commits that changed selected code.
# Batch source reads via a persistent cat-file process.
cat=sp.Popen(['git','cat-file','--batch'],stdin=sp.PIPE,stdout=sp.PIPE,cwd=R)
def read_obj(oid):
    cat.stdin.write(oid.encode()+b'\n');cat.stdin.flush()
    head=cat.stdout.readline().split();data=cat.stdout.read(int(head[-1]));cat.stdout.read(1);return data
# Use git's binary tree representation to avoid per-tree process startup.
def write_obj(kind,data):
    h=hashlib.sha1(kind.encode()+b' '+str(len(data)).encode()+b'\0'+data).hexdigest()
    dest=repo/'objects'/h[:2]/h[2:]
    if not dest.exists():
        import zlib
        dest.parent.mkdir(exist_ok=True);dest.write_bytes(zlib.compress(kind.encode()+b' '+str(len(data)).encode()+b'\0'+data))
    return h
blobseen=set();omit=set();secret=re.compile(rb'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----|(?:gh[pousr]_[A-Za-z0-9]{26,}|github_pat_[A-Za-z0-9_]{35,}|AIza[0-9A-Za-z_-]{35}|AKIA[A-Z0-9]{16}|sk-(?:proj-|ant-)?[A-Za-z0-9_-]{32,})')
def validblob(path,data):
    return len(data)<16*1024**2 and b'\0' not in data[:2048] and not secret.search(data)
def ft(oid,pre):
    key=(oid,pre)
    if key in treecache:return treecache[key]
    raw=read_obj(oid);pos=0;out=[]
    while pos<len(raw):
        spc=raw.index(b' ',pos);nul=raw.index(b'\0',spc+1)
        mode=raw[pos:spc];n=raw[spc+1:nul].decode('utf8');child=raw[nul+1:nul+21].hex();hdr=raw[pos:nul+1];pos=nul+21
        path=pre+n
        if mode==b'40000' and path in ancestor_heads:
            result=ft(child,path+'/')
            if result:out.append(hdr+bytes.fromhex(result))
        elif mode in (b'100644',b'100755') and path in specs:
            if child not in blobseen and child not in omit:
                data=read_obj(child)
                if validblob(path,data):write_obj('blob',data);blobseen.add(child)
                else:omit.add(child)
            if child in blobseen:out.append(hdr+bytes.fromhex(child))
    res=write_obj('tree',b''.join(out)) if out else ''
    treecache[key]=res;return res
for commit in commits:
    h,body=read_obj(commit).split(b'\n\n',1);headers=h.splitlines()
    tree=ft(headers[0].split()[1].decode(),'')
    parents=list(dict.fromkeys(mapped[x.split()[1].decode()] for x in headers if x.startswith(b'parent ')))
    parents=[p for p in parents if p]
    if not tree:mapped[commit]=parents[0] if parents else '';continue
    if len(parents)==1 and trees[parents[0]]==tree:mapped[commit]=parents[0];continue
    attrs=[x for x in headers if x.startswith((b'author ',b'committer ',b'encoding '))]
    data=b'\n'.join([b'tree '+tree.encode(),*[b'parent '+p.encode() for p in parents],*attrs])+b'\n\n'+body
    dest=write_obj('commit',data);mapped[commit]=dest;trees[dest]=tree
cat.stdin.close();cat.wait()
for ref in refs:
    oid=git('rev-parse',ref,root=True).decode().strip();dest=mapped[oid]
    if dest:
        target='refs/heads/history/'+ref.removeprefix('refs/heads/')
        git('update-ref',target,dest)
head=mapped[git('rev-parse','HEAD',root=True).decode().strip()]
env2=dict(os.environ,GIT_INDEX_FILE=str(S/'working.index'))
git('read-tree','--empty',env=env2)
rows=[]
for path in sorted(current):
    p=R/path;data=p.read_bytes()
    if not validblob(path,data):continue
    blob=write_obj('blob',data);rows.append(b'100644 '+blob.encode()+b'\t'+path.encode()+b'\0')
git('update-index','-z','--index-info',input=b''.join(rows),env=env2)
tree=git('write-tree',env=env2).decode().strip()
previous=sp.run(['git','--git-dir='+str(repo),'rev-parse','--verify','refs/heads/main'],capture_output=True)
if previous.returncode==0:
    prior=previous.stdout.decode().strip()
    previous_tree=git('rev-parse',prior+'^{tree}').decode().strip()
else:
    prior=None
if prior and previous_tree==tree:
    new=prior
else:
    parents=['-p',head]
    if prior and prior!=head:parents.extend(('-p',prior))
    new=git('-c','user.name=Wayfarer Backup','-c','user.email=backup@localhost','commit-tree',tree,*parents,'-m','逐光：当前源码工作树快照（包含未提交开发进度）').decode().strip()
git('update-ref','refs/heads/main',new);git('symbolic-ref','HEAD','refs/heads/main')
git('fsck','--full','--no-dangling')
if publish:
    git('push','--atomic',REMOTE,'refs/heads/main:refs/heads/main','refs/heads/history/*:refs/heads/history/*')
    actual=git('ls-remote',REMOTE,'refs/heads/main').split()[0].decode()
    if actual!=new:raise RuntimeError('GitHub main differs from the verified local snapshot')
print(json.dumps(dict(main=new,original=git('rev-parse','HEAD',root=True).decode().strip(),files=len(rows),historical=len(trees),branches=git('for-each-ref','--format=%(refname:short)','refs/heads').decode().splitlines(),withheldHistoricalBlobs=len(omit)),indent=1))
