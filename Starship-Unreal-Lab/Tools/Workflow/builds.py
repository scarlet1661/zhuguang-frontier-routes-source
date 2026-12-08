"""Inventory program files only; intern closed, SHA-receipted QA payloads in place."""
import argparse
import hashlib
import json
import os
import stat
import subprocess
import uuid
from collections import Counter, defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
BUILDS = LAB / 'Builds'
EV = LAB / 'Automation/Evidence'
OUT = EV / 'Workflow290'
NORMAL = EV / 'Dock288-20261101/normal'
PROTECTED = {'playerdata', 'saved', 'userdir', 'verification', 'testprofiles'}

def load(path):
    return json.loads(path.read_bytes())

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def safe(path, root):
    absolute = Path(os.path.abspath(path))
    if not absolute.is_relative_to(root) or PROTECTED.intersection(p.lower() for p in absolute.relative_to(root).parts):
        raise ValueError(f'outside program scope: {path}')
    for p in (absolute, *absolute.parents):
        if p.exists() and p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f'linked path: {p}')
        if p == root:
            break
    return absolute

def role(name):
    if name == 'Wayfarer-Playable-273':
        return 'active-portable'
    if name == 'Wayfarer-Playable-288':
        return 'distribution-source'
    if name == Path(load(EV/'Desktop259-20261031/desktop-installation.json')['executable']).relative_to(BUILDS).parts[0]:
        return 'desktop'
    if '-test-' in name:
        return 'isolated-QA'
    return 'retain-unclassified-or-historical'

def inventory():
    keys = load(NORMAL/'installed.json')['hashes']
    records = {}
    for folder in BUILDS.iterdir():
        if not folder.is_dir() or folder.is_junction():
            continue
        roots = []
        for root in (folder, folder/'Windows'):
            files = {}
            for rel in keys:
                p = safe(root/rel, BUILDS)
                if p.is_file():
                    files[rel] = p.stat().st_size
            if files:
                roots.append({'root':str(root), 'programBytes':sum(files.values()), 'files':len(files)})
        records[folder.name] = {'role':role(folder.name), 'programs':roots}
    write(OUT/'inventory.json', records)
    return records

def candidates():
    groups = defaultdict(set)
    allowed = load(NORMAL/'installed.json')['hashes']
    for pattern in ('*/static.json','*/revision*/static.json','*/build-*/static.json','*/shipping/static.json','*/shipping/revision*/static.json'):
        for receipt in EV.glob(pattern):
            data = load(receipt)
            root = Path(data.get('root',''))
            if not root.is_relative_to(BUILDS) or len(root.relative_to(BUILDS).parts)!=2 or root.name!='Windows' or '-test-' not in root.parent.name:
                continue
            for rel, sha in data.get('hashes',{}).items():
                if rel in allowed and Path(rel).suffix.lower() in {'.ucas','.pak','.pdb','.dll','.utoc'}:
                    p = safe(root/rel,BUILDS)
                    if p.is_file() and p.stat().st_size >= 1024*1024:
                        groups[(rel,sha)].add(p)
    return groups

def intern(apply):
    result = {'applied':apply,'paths':[], 'releasedPayloadBytes':0,'alreadyShared':0}
    seen_hash = {}
    for (rel, sha), paths in sorted(candidates().items()):
        if len(paths)<2:
            continue
        eligible=[]
        for path in sorted(paths):
            s=path.stat()
            key=(s.st_dev,s.st_ino,s.st_mtime_ns,s.st_size)
            if key not in seen_hash:
                seen_hash[key]=digest(path)
            if seen_hash[key]==sha:
                eligible.append(path)
        if len(eligible)<2:continue
        anchor=eligible[0]
        if anchor.stat().st_nlink>1 and anchor.stat().st_mode & stat.S_IWRITE:
            continue  # An outside, writable link must never acquire our read-only flag.
        for dest in eligible[1:]:
            if anchor.samefile(dest):
                result['alreadyShared']+=1
                continue
            before=dest.stat()
            if before.st_nlink!=1 or not before.st_mode & stat.S_IWRITE:continue
            result['paths'].append({'file':str(dest),'source':str(anchor),'sha256':sha,'bytes':before.st_size})
            if apply:
                tmp = dest.with_name('.wf-intern-'+uuid.uuid4().hex)
                if anchor.stat().st_mode & stat.S_IWRITE:
                    anchor.chmod(stat.S_IREAD)
                os.link(anchor,tmp)
                # Both originals are complete until ReplaceFile; no destructive directory operation.
                try:
                    os.replace(tmp,dest)
                except BaseException:
                    # By design never clear read-only on a shared inode.
                    raise RuntimeError(f'Atomic replace failed, original intact; inspect temporary link {tmp}')
                if not dest.samefile(anchor) or dest.stat().st_mode & stat.S_IWRITE or digest(dest)!=sha:
                    raise RuntimeError(f'link verification failed {dest}')
                result['releasedPayloadBytes']+=before.st_size
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['inventory','plan','apply','verify'])
    a=parser.parse_args().action
    if a=='inventory':
        print(len(inventory()),'release folders inventoried')
    elif a=='verify':
        report=load(OUT/'intern-applied.json')
        for row in report['paths']:
            p=safe(Path(row['file']),BUILDS)
            assert p.samefile(row['source']) and not p.stat().st_mode & stat.S_IWRITE and digest(p)==row['sha256']
        print('verified',len(report['paths']),report['releasedPayloadBytes'])
    else:
        if a=='apply':
            check = subprocess.run(['powershell','-NoProfile','-NonInteractive','-Command',
                "if(Get-Process -Name 'WayfarerCandidate*' -ErrorAction SilentlyContinue){exit 1}; exit 0"],
                creationflags=subprocess.CREATE_NO_WINDOW)
            if check.returncode:raise SystemExit('Close the running QA client before interning')
            if not (OUT/'intern-plan.json').is_file():raise SystemExit('Inventory and plan first')
        r=intern(a=='apply')
        dest=OUT/('intern-applied.json' if a=='apply' else 'intern-plan.json')
        if a!='apply' or r['paths'] or not dest.exists():write(dest,r)
        print(a,len(r['paths']),sum(row['bytes'] for row in r['paths']),r['alreadyShared'])
