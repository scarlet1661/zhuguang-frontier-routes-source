"""Recover this one terminal interrupted host, without claiming an exact lost RAM-only source rollback."""
import json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Manufacturing446'
sys.path[:0]=[str(LAB/'Tools'),str(LAB/'Tools/World279')]
import native as runner
from Session370.capture import sha,read,write,sources
out=E/'native/20261111-094539-352293';host=runner.HOST
runner.idle(host)
assert read(out/'panel.json')['passed'] and sources()==read(out/'production-source-hashes.json')
assert (host/'processing268-marker.json').is_file()
src=Path('Plugins/WayfarerRuntime/Source/WayfarerRuntime');before={};after={}
manifest=read(out/'overlay.json')
for row in manifest['changes']:
    p=host/src/row['path']
    assert p.is_file() and sha(p)==row['candidateSHA256'],'Host changed since interruption: '+str(p)
template=LAB/'Tools/Processing268/WayfarerProcessing268AuditCommandlet.cpp'
assert sha(host/src/'Private'/template.name)==sha(out/'harness.cpp')
binary=host/'Plugins/WayfarerRuntime/Binaries/Win64/UnrealEditor-WayfarerRuntime.dll'
compiled=dict(path=str(binary),sha256=sha(binary))
# Preserve exact evidence of the interrupted host source before canonical reset.
backup=out/'interrupted-source'
for p in (LAB/src).rglob('*'):
    if p.suffix not in ('.h','.cpp','.inl','.cs'):continue
    q=host/src/p.relative_to(LAB/src)
    if q.is_file() and sha(q)!=sha(p):
        b=backup/p.relative_to(LAB/src);b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(q,b);before[str(q)]=sha(q)
    q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);after[str(q)]=sha(q)
removed=[]
for row in manifest['changes']:
    if row['originalSHA256'] is not None:continue
    p=host/src/row['path']
    assert p.resolve().is_relative_to((host/src).resolve()) and not p.is_symlink() and not (LAB/src/row['path']).exists()
    assert sha(p)==row['candidateSHA256'];b=backup/row['path'];b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,b)
    p.unlink();removed.append(str(p))
shutil.copy2(template,host/src/'Private'/template.name)
proof=read(E/'native/20261111-094409-535214/host-restored.json');restored={}
for path,expected in proof['binaries'].items():
    p=Path(path);b=out/'host-rollback'/p.name
    assert p.resolve().is_relative_to(host.resolve()) and not p.is_symlink() and sha(b)==expected
    shutil.copy2(b,p);assert sha(p)==expected;restored[path]=expected
mf=host/'Intermediate/Build/Win64/x64/UnrealEditor/Development/Makefile.bin'
shutil.copy2(out/'prior-Makefile.bin',mf)
write(out/'host-restored.json',dict(passed=True,binaries=restored,sourceMode='canonical current production source plus original fixed commandlet; not exact pre-run host source',
    interruption='Tool continuation terminated Python after native report, before finally. In-memory source rollback was lost; no worker survived.',
    compiledModule=compiled,beforeSourceHashes=before,canonicalSourceHashes=after,removedCandidateOnlyFiles=removed,personalSaveAccessed=False))
print('Terminal host recovered; native report retained; production untouched. Exact prior host sources unavailable, canonical base recorded.')
