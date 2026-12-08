"""Native compact panes, command guards and existing presentation regressions."""
import ctypes,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent));from Review392 import verify as prior
guards=prior.guards;trade=prior.trade;WIDGET=prior.WIDGET
SOURCES=(*prior.SOURCES,'Private/WayfarerPracticeHUD393.inl')
OUT=trade.E/'Review393/native-client';CAPTURE=False;CAPTURE_REASON='NullRHI; actual-client layout requires separate Shipping evidence.';BUILD_WAIT=600
def instrument(hud,sales):
 hud,sales=prior.instrument(hud,sales)
 # New layout has one toggle per active/paused pane, and no action on results.
 hud=trade.one(hud,'Checked==16','Checked==4')
 hud=trade.one(hud,'    Map AuditLayout()const{',(HERE/'HudNative.inl').read_text('utf8')+'\n    Map AuditLayout()const{')
 sales=trade.one(sales,'Measurements=Widget->Measure296();','Measurements=Widget->Measure296();Set(Measurements,"compact393",Widget->VerifyCompact393());')
 return hud,sales
def validate_native(report):
 r=prior.validate_native(report);f=report['stability']['compact393'];assert f['passed'],f
 return dict(r,compact393=f)
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 def hashes():
  root=trade.LAB/trade.SOURCE
  return {p.relative_to(root).as_posix():trade.sha(p) for p in root.rglob('*') if p.is_file()}
 before=hashes();guards.NEGATIVE=False;guards.suite296.OUT=Path('native393')
 guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
 with prior.prior.prior.prior.locker_assets():trade.main(suite=sys.modules[__name__])
 assert before==hashes()
 r=trade.read(OUT/'verified.json');trade.write(OUT.parent/'cpu.json',dict(passed=r['passed'],sourceHashes=before,verification=r))
