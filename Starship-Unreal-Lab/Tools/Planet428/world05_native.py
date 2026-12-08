"""Reuse the accepted native importer for the 17 new interior meshes only."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
LAB = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(LAB / 'Tools/World279'))
import native as guard
sys.path.insert(0, str(LAB / 'Tools'))
from Workflow.resource_budget import reserve
from Session370.capture import read, write, sha
HOST = LAB / 'Automation/Work/Exterior427Assets'
OUT = LAB / 'Automation/Evidence/Planet428/world05-native'


def main():
    guard.idle(HOST)
    assert read(OUT.parent / 'world05/cpu.json')['cpuPassed']
    assert not (OUT / 'receipt.json').exists()
    args = [str(guard.base.ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'), str(HOST / 'HostProject.uproject'),
            '-run=pythonscript', '-script=' + str(Path(__file__).with_name('world04_assets.py')), *guard.FLAGS]
    for phase in ('create', 'reload'):
        env = dict(os.environ, WF428_ART_PHASE=phase, WF428_ART_KIND='world05', WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
        with reserve('texture', timeout=60):
            result = guard.hidden(args, HOST, env, phase, OUT)
        assert result == 0 and read(OUT / (phase + '.json'))['passed']
    assert read(OUT / 'create.json') == read(OUT / 'reload.json')
    receipt = read(OUT / 'reload.json')
    assert len(receipt['rows']) == 17
    receipt['assets'] = {str(p.relative_to(HOST)): sha(p) for p in (HOST / 'Content/Station428').rglob('*.uasset')}
    receipt['packageSHA256'] = read(OUT.parent / 'world05/cpu.json')['packageSHA256']
    write(OUT / 'receipt.json', receipt)
    print('17 interior meshes imported/reopened; local assembly yaw +90, no installed content, no GPU.')


if __name__ == '__main__':
    main()
