"""Publish read-only native panel outputs for the bounded author task."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Haul507';sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow.shared_markdown import replace_section
native=Path(read(E/'native-current.json')['folder'])
assert all(read(native/(n+'-result.json'))['passed'] for n in ('start','continue','finish'))
frames=[]
for p in sorted(native.glob('*-panel.json')):
    state=native/(p.name.removesuffix('-panel.json')+'-state.json')
    frames.append(dict(id=p.stem.removesuffix('-panel'),panel=str(p),panelSHA256=sha(p),state=str(state),stateSHA256=sha(state)))
index=E/'snapshots-for-claude.json'
write(index,dict(task='MAIN507',native=True,ordinaryClient=False,syntheticSave=True,frames=frames,
    semantics='Money and job state from actual session commits. Navigation here uses explicit endpoint fixtures; ordinary client still pending.'))
contract=L/'Docs/ArtContracts/ART-UI-18-npc-haul-main507.json';r=read(contract)
r['status']='Native transactions passed; ordinary client and visual acceptance pending'
r['nativeSnapshots']=dict(path=str(index),sha256=sha(index))
r['sourceHashes']={str(p.relative_to(L)):sha(p) for p in (
    L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerNpcHaul.cpp',
    L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerShipyardPanel.cpp',
    L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerShipyard463.inl')}
write(contract,r)
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    raw=p.read_bytes();a='工程接口与独立档快照随后补在同一契约，不要求作者等待时反复出包。'.encode()
    b='工程三进程事务已通过，八份原生面板/状态快照见Haul507/snapshots-for-claude.json，路径与SHA已补同一契约；这是事务夹具，不是实际航行或GPU证据。'.encode()
    from Workflow.shared_markdown import atomic_write
    assert raw.count(a)==1
    atomic_write(p,raw.replace(a,b),expected=raw)
print('Native panel states supplied to Claude; frozen author packages unchanged.')
