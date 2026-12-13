"""Archive editable artwork only. Excludes all third-party visual references,
playback evidence, client binaries, configs, saves, logs and working scripts.
"""
from isolate import OUT,digest,load
import hashlib,json
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path

def contents():
    table={}
    def take(path,sig):
        if path.resolve(strict=True)!=path or path.suffix not in ('.fbx','.png','.json'):
            raise ValueError(path)
        name=path.relative_to(OUT).as_posix()
        assert sig==digest(path) and name not in table
        table[name]=sig
    for item in ('dockroom104','wardrobe104','pressure103','tray105','sill'):
        d=OUT/item;record=load(d/'receipt.json')
        for name,sig in (record['exports'] if item!='sill' else {'SM_SillOuter.fbx':record['source']}).items():
            assert name==Path(name).name
            take(d/name,sig)
        for name in ['receipt.json','pattern.json','bends.json','hanger.json','proof.json']:
            p=d/name
            if p.is_file():take(p,digest(p))
    d=OUT/'illumination-crossing107'
    take(d/'map.json',digest(d/'map.json'))
    take(d/'T_Shade.png',load(d/'map.json')['sha256'])
    raw=OUT/'air-cells'/'44869fbed55437d4e528bba40b957bc16d731b1d26c4e01123accf1c57721501.json'
    assert raw.stem==load(raw)['inputs']
    take(raw,digest(raw))
    take(raw.with_suffix('.png'),load(raw)['field'])
    return table

def archive():
    table=contents()
    name='首趟货运-红隼与三港美术原件.zip'
    target=OUT/name
    body=json.dumps(table,sort_keys=True,indent=2,ensure_ascii=False).encode('utf8')
    def verify(path):
        with ZipFile(path,'r') as z:
            assert z.read('files.json')==body
            assert sorted(z.namelist())==sorted(['files.json',*table])
            for member,h in table.items():
                with z.open(member,'r') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h
    if not target.exists():
        with TemporaryDirectory(dir=OUT) as tmp:
            this=Path(tmp)/name
            with ZipFile(this,'x',compression=ZIP_DEFLATED,compresslevel=2) as z:
                for path in sorted(table):z.write(OUT/path,path)
                z.writestr('files.json',body)
            verify(this)
            this.rename(target)
    assert target.resolve()==target
    verify(target)
    print(len(table),name,target.stat().st_size,digest(target))

if __name__=='__main__':
    if not __debug__:raise ValueError('Run with assertions')
    archive()
