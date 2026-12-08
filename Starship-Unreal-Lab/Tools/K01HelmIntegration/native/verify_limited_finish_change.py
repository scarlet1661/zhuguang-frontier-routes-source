"""Identify every cooked file affected by a localized finish adjustment."""
import json
from pathlib import Path
import sys

old,new=(Path(v).resolve() for v in sys.argv[1:3])
sub=Path('host/Saved/Cooked/Windows/K01Native/Content/K01HelmNative')
def files(root):
    return {p.relative_to(root/sub) for p in (root/sub).rglob('*') if p.is_file()}

old_files=files(old);new_files=files(new)
added={p.as_posix() for p in new_files-old_files}
new_light=(new/'footwell-light.json').is_file() and not (old/'footwell-light.json').is_file()
expected_added={f'Materials/M_K01_FootwellWindowTransmission.{ext}' for ext in ('uasset','uexp')} if new_light else set()
if old_files-new_files or added!=expected_added:raise ValueError(f'Unexpected cooked inventory {old_files-new_files}, {added}')
changed=sorted(str(p.as_posix()) for p in old_files if (old/sub/p).read_bytes()!=(new/sub/p).read_bytes())
transfer=json.loads((new/'glare-transfer.json').read_bytes())
allowed={Path(transfer[key]).name for key in ('asset','clothAsset') if key in transfer}
if new_light:
    if changed:raise ValueError(changed)
elif not changed or any(Path(p).stem not in allowed for p in changed):raise ValueError(changed)
report={'baseline':old.name,'filesCompared':len(old_files),'identicalFiles':len(old_files)-len(changed),'changed':changed,'added':sorted(added)}
(new/'limited-change.json').write_text(json.dumps(report,indent=1),encoding='utf8')
print(report)
