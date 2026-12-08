"""Single focused NullRHI run: real widgets/guards, no unrelated cargo or flight replay."""
import ctypes,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.dont_write_bytecode=True;sys.path.insert(0,str(HERE.parent))
from Review393 import verify as old
trade=old.trade;SOURCES=old.SOURCES
WIDGET=HERE/'empty.inl';OUT=trade.E/'Review396/native';CAPTURE=False;BUILD_WAIT=600
def instrument(hud,sales):
 hud=trade.one(hud,'    Map AuditLayout()const{',(HERE/'HudNative.inl').read_text('utf8')+'\n    Map AuditLayout()const{')
 sales='''
WFData::Map RunOutlets293(AWayfarerGameRuntime& R,bool Visual){
 const bool Own=!FSlateApplication::IsInitialized();
 if(Own){FSlateApplication::Create(MakeShareable(FNullApplication::CreateNullApplication()));FSlateApplication::Get().InitializeRenderer(FModuleManager::LoadModuleChecked<ISlateNullRendererModule>("SlateNullRenderer").CreateSlateNullRenderer());}
 ON_SCOPE_EXIT{if(Own)FSlateApplication::Shutdown();};
 auto Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));
 auto UI=SNew(SWayfarerClient).Runtime(&R).Font(Font);auto Result=UI->VerifyVariants396();auto Negative=UI->VerifyVariants396(true);
 return Make({{"passed",B(Result,"passed")&&!B(Negative,"passed")},{"readOnlyProjection",B(Result,"campaignPreserved")},{"receipts",List()},{"variants396",Result},{"negativeDetected",!B(Negative,"passed")}});
}
'''
 return hud,sales
def validate_native(report):
 assert report['variants396']['passed'] and report['negativeDetected'],report
 return dict(focused=report['variants396'],negativeDetected=report['negativeDetected'])
if __name__=='__main__':
 ctypes.windll.kernel32.SetErrorMode(0x8003)
 old.guards.suite296.prior.check_ubt_trace_access(['UnrealBuildTool.dll'])
 with old.prior.prior.prior.prior.locker_assets():trade.main(suite=sys.modules[__name__])
 sys.path.insert(0,str(HERE.parent/'Workflow'));from plan import source_hashes
 r=trade.read(OUT/'verified.json');trade.write(OUT.parent/'cpu.json',dict(passed=r['passed'],sourceHashes=source_hashes(),focused=r['focused'],negativeDetected=r['negativeDetected'],verification=r))
