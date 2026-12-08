"""Bounded terminal-layout probe and player completion retry; no production edits."""
import argparse
import ctypes
import importlib.util
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('session370_capture', LAB/'Tools/Session370/capture.py')
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
core.OUT = LAB/'Automation/Evidence/Session372'
core.SHOTS = {
    106: ['takeover-console-12', 'takeover-console-followup', 'takeover-console-settled',
          'player-completion-failed', 'player-completion-retried'],
    107: ['player-completed-reopen-first'],
}
PROBE = LAB/'Tools/Session372/probe.inl'


def edit(name, raw):
    if name == 'WayfarerCrew368Audit.inl':
        return PROBE.read_bytes()
    if name == 'WayfarerPackageAudit.cpp':
        return core.edit_source(name, raw)
    assert name == 'WayfarerClientHUD.cpp'
    text = raw.decode('utf-8-sig').replace('\r\n', '\n')
    old = 'return Make({{"detailScrollMax",Scroll?Scroll->GetScrollOffsetOfEnd():0.f}'
    assert text.count(old) == 1
    new = '''auto ProbeGeo=Root->GetCachedGeometry();auto ProbeSize=ProbeGeo.GetAbsoluteSize();auto ProbePos=ProbeGeo.GetAbsolutePosition();
        return Make({{"probeFrame",double(GFrameCounter)},{"probeBuilds",double(Builds)},{"probeRootX",ProbePos.X},{"probeRootY",ProbePos.Y},{"probeRootWidth",ProbeSize.X},{"probeRootHeight",ProbeSize.Y},{"probeDesiredWidth",Root->GetDesiredSize().X},{"probeDesiredHeight",Root->GetDesiredSize().Y},{"detailScrollMax",Scroll?Scroll->GetScrollOffsetOfEnd():0.f}'''
    return text.replace(old, new).encode('utf-8')


def build():
    seed = core.native_identity()
    sys.path.insert(0, str(LAB/'Tools/Patrol334'))
    import flight_audit as builder
    builder.OUT = core.OUT/'shipping'
    builder.OUT.mkdir(parents=True, exist_ok=True)
    assert not (builder.OUT/'build.json').exists(), 'Never overwrite a tested candidate'
    core.write(core.OUT/'audit-inputs.json', {
        'sourceSha256': core.sha(LAB/'Tools/Session370/finish.inl'),
        'probeSha256': core.sha(PROBE), 'driverSha256': core.sha(Path(__file__)),
        'seedSha256': core.sha(seed), 'purpose': 'MAIN372 layout and player completion refusal',
    })
    builder.build(prepare=core.native_identity, audit=LAB/core.SOURCE/'Private/WayfarerPatch323Audit.inl',
                  edit_names={'WayfarerCrew368Audit.inl', 'WayfarerPackageAudit.cpp', 'WayfarerClientHUD.cpp'},
                  edit_source=edit, marker='session372 isolated continuation at haven')


if __name__ == '__main__':
    ctypes.windll.kernel32.SetErrorMode(0x8003)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('build', 'gate', 'capture'))
    p.add_argument('--height', type=int, choices=(720, 1080), default=720)
    args = p.parse_args()
    if args.action == 'build':
        build()
    elif args.action == 'gate':
        print(core.gate()[1])
    else:
        identity = core.read(core.OUT/'audit-inputs.json')
        assert identity['probeSha256'] == core.sha(PROBE)
        assert identity['driverSha256'] == core.sha(Path(__file__))
        print(core.capture(args.height))
