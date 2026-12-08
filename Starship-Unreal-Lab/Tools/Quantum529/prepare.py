"""Prepare one-frame diagnostics outside production; no editor/build/GUI launch."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

LAB = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).parent
EVIDENCE = LAB / 'Automation/Evidence/Quantum529'
PRIVATE = LAB / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    out = EVIDENCE / 'prepared'
    out.mkdir(parents=True, exist_ok=True)
    current = PRIVATE / 'WayfarerRoute527Audit.inl'
    source = current.read_text('utf-8')
    replacements = [
        ('Map Route527(', 'Map Route529('),
        ('static int Group=0,View=0;', 'static FQuantumProbe529 Probe;static bool ProbePending=false;\n static int Group=1,View=1;'),
        ('  {"samples",Images},', '  {"diagnosticOnly",true},{"depthProbe",Probe.Record},\n  {"samples",Images},'),
        (' if(!ActionsDone){', ''' if(ProbePending){
  if(!Probe.Finish())return {};
  ProbePending=false;
  if(!B(Probe.Record,"depthReady"))return Fail(TEXT("quantum529 native depth capture must be available"));
 }
 if(!ActionsDone){'''),
        ('  const bool Ready=S0.Phase==Wanted&&(Group!=2||S0.PhaseProgress>=.5);',
         '  const bool Ready=S0.Phase==Wanted&&S0.PhaseProgress>=.065;'),
        ('  Armed=true;View=0;SetView(false);PreviousFlow=-1;return {};',
         '  Armed=true;View=1;SetView(true);PreviousFlow=-1;return {};'),
        ('  ShotPath=Directory/(Name+TEXT(".png"));',
         '  Probe.Begin(R,Pilot,*HUD);ProbePending=true;\n  ShotPath=Directory/(Name+TEXT(".png"));'),
        (' Pending=false;\n if(View==0)', ' Pending=false;return End(true);\n if(View==0)'),
    ]
    for before, after in replacements:
        assert source.count(before) == 1, before
        source = source.replace(before, after, 1)
    # Only a diagnostic frame; no claim that this abbreviated trip arrived.
    assert '"arrived",G.Session.Dock()==TEXT("meadow")' in source
    source = source[:source.index(' if(View==0)', source.index('Pending=false;return End(true);'))] + '\n}\n'
    (out / 'WayfarerRoute529Audit.inl').write_bytes(source.encode('utf-8'))
    (out / 'WayfarerQuantum529Diagnostics.inl').write_bytes((TOOLS / 'diagnostics.inl').read_bytes())
    required = [
        'Components/SceneCaptureComponent2D.h', 'Engine/TextureRenderTarget2D.h',
        'TextureResource.h', 'UObject/StrongObjectPtr.h',
        'WayfarerWorldReference.h', 'WayfarerPlanetTerrain.h',
    ]
    patch_source = PRIVATE / 'WayfarerPackageAudit.cpp'
    before = patch_source.read_text('utf-8')
    after = before
    for header in required:
        line = '#include "' + header + '"'
        if line not in after:
            after = line + '\n' + after
    anchor = '#include "WayfarerRoute527Audit.inl"'
    assert after.count(anchor) == 1
    after = after.replace(anchor, anchor + '\n#include "WayfarerQuantum529Diagnostics.inl"\n#include "WayfarerRoute529Audit.inl"')
    anchor = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRoute527")))'
    assert after.count(anchor) == 1
    dispatch = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerQuantum529"))){if(auto Result=Route529(R,*Person)){PresentationMetrics=Result;Check(TEXT("quantum529 bounded native diagnostic"),B(Result,"passed"));Finish(R);}return;}\n'
    after = after.replace(anchor, dispatch + anchor)
    diff = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                                       fromfile='WayfarerPackageAudit.cpp', tofile='WayfarerPackageAudit.cpp'))
    (out / 'audit-registration.patch').write_bytes(diff.encode('utf-8'))
    for script in TOOLS.glob('*.py'):
        ast.parse(script.read_text('utf-8'))
    report = dict(
        task='MAIN529', applied=False, compiled=False, runtimeVerified=False,
        inputs=[dict(path=str(p), sha256=sha(p)) for p in (current, patch_source, TOOLS / 'diagnostics.inl')],
        prepared=[dict(path=str(p), sha256=sha(p)) for p in sorted(out.iterdir()) if p.is_file()],
        entry='-WayfarerQuantum529, existing independent synthetic C03 haven fixture, phase 108',
        budget=dict(resolution=[1920,1080], screenshots=1, transientRenderTargetMiB=31.640625,
                    depthPasses=1, simulations='natural delta to quantum only; no arrival claim'),
        nativeData=['FX and celestial components actual transforms, materials and visibility',
                    'actual normalized HUD masks and viewport', 'planet terrain state/background distance',
                    'six unclamped RGBA32F depth samples from a same-view additional base pass'],
        interpretation='Depth probe is a separate draw, not exact main-view attachment readback. Threshold equality or missing background must remain inconclusive; do not auto-approve a root cause.',
        next='After UE repair: integrate these opt-in files, register existing safe capture runner, build once, capture one 1080 frame. No camera or material changes in the diagnosis build.',
        protected='No production code/assets/bindings, personal saves, Unity, desktop, author source/package changes.')
    (EVIDENCE / 'diagnostic-preparation.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print('Prepared diagnostics and registration patch; production unchanged. C++ uncompiled pending UE repair.')


if __name__ == '__main__':
    main()
