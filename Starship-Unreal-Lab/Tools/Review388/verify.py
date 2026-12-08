"""Actual practice-camera lifecycle plus the existing presentation regressions, without GPU."""
import ctypes,sys,contextlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(HERE.parent))
from UI297 import verify as guards
trade=guards.trade;WIDGET=guards.WIDGET
SOURCES=(*guards.SOURCES,'Private/WayfarerPracticeHUD387.inl','Private/WayfarerPracticeMotion388.inl')
OUT=trade.E/'Review388/native-client';CAPTURE=False
CAPTURE_REASON='Native camera and state checks use NullRHI; ordinary Shipping has separate visual acceptance.'
BUILD_WAIT=600
def instrument(hud,sales):
 hud,sales=guards.instrument(hud,sales)
 hud=trade.one(hud,'    Map AuditLayout()const{',(HERE.parent/'Review387/HudNative.inl').read_text('utf8')+'\n'+(HERE/'HudNative.inl').read_text('utf8')+'\n    Map AuditLayout()const{')
 hud='#include "WayfarerFlightVisuals.h"\n'+hud
 hud='#include "Camera/CameraActor.h"\n#include "Camera/CameraComponent.h"\n#include "Components/SceneComponent.h"\n'+hud
 sales=trade.one(sales,'Measurements=Widget->Measure296();','Measurements=Widget->Measure296();\n'+(HERE.parent/'Review385/CameraNative.inl').read_text('utf8')+'\n'+(HERE.parent/'Review386/PatrolNative.inl').read_text('utf8')+'\nSet(Measurements,"patch387",Widget->VerifyPatch387());Set(Measurements,"motion388",Widget->VerifyMotion388());')
 return hud,sales
def validate_native(report):
 r=guards.validate_native(report);c=report['stability']['camera385'];assert c['passed'],c
 p=report['stability']['patrol386'];assert p['passed'],p
 h=report['stability']['patch387'];assert h['passed'],h
 m=report['stability']['motion388'];assert m['passed'],m
 return dict(r,camera385=c,patrol386=p,patch387=h,motion388=m)

@contextlib.contextmanager
def locker_assets():
 trade.runner.idle(trade.runner.HOST)
 source=trade.LAB/'Content/Locker331'
 files={trade.runner.HOST/'Content/Locker331'/p.name:p.read_bytes() for p in source.glob('*.uasset')}
 assert len(files)==9
 before={p:p.read_bytes() if p.exists() else None for p in files}
 try:
  for p,b in files.items():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  yield
 finally:
  for p,b in before.items():
   if b is None:p.unlink(missing_ok=True)
   else:p.write_bytes(b)
  assert all((p.read_bytes()==b if b is not None else not p.exists()) for p,b in before.items())
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 def hashes():
  root=trade.LAB/trade.SOURCE
  return {p.relative_to(root).as_posix():trade.sha(p) for p in root.rglob('*') if p.is_file()}
 before=hashes();guards.NEGATIVE=False;guards.suite296.OUT=Path('native388')
 guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
 with locker_assets():trade.main(suite=sys.modules[__name__])
 assert before==hashes()
 r=trade.read(OUT/'verified.json')
 trade.write(OUT.parent/'cpu.json',dict(passed=r['passed'],sourceHashes=before,verification=r))
