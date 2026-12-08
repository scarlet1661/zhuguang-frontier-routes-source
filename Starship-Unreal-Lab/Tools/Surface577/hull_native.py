"""Read six installed assets in the existing isolated NullRHI host, then remove exact copies."""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from diagnose import L, E, ref, read, sha, write, module


def main():
    host = L / 'Automation/Work/Release382Assets'
    out = E / 'hull-native'
    assert not out.exists(), 'Keep any prior attempt; inspect it instead of overwriting.'
    guard = module('guard577', L / 'Tools/World279/native.py')
    guard.idle(host)
    names = ['Content/Exterior408/Materials/M_K01_Surface.uasset',
             'Content/Exterior408/Textures/T_BaseColor.uasset',
             'Content/Exterior408/Textures/T_ORM.uasset',
             'Content/Exterior417/Materials/MI_K01StarboardHullFore.uasset',
             'Content/Exterior417/Textures/T_K01StarboardHullFore_BC.uasset',
             'Content/Exterior417/Textures/T_K01StarboardHullFore_ORM.uasset']
    for name in names:
        assert (L / name).is_file() and not (host / name).exists(), name
    pins = {name: sha(L / name) for name in names}
    out.mkdir(parents=True)
    write(out / 'inputs.json', dict(task='MAIN577', inputs=pins,
        script=ref(Path(__file__).with_name('read_hull_native.py')), scope='Read only; no import or asset save'))
    copied = []
    try:
        for name in names:
            target = host / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((L / name).read_bytes())
            copied.append(name)
        args = [str(guard.base.ENGINE / 'Binaries/Win64/UnrealEditor-Cmd.exe'),
                str(host / 'HostProject.uproject'), '-run=pythonscript',
                '-script=' + str(Path(__file__).with_name('read_hull_native.py')), *guard.FLAGS]
        env = dict(os.environ, WF577_LAB=str(L), WAYFARER_COMMANDLET='1', PYTHONDONTWRITEBYTECODE='1')
        sys.path.insert(0, str(L / 'Tools/Workflow'))
        from resource_budget import reserve
        with reserve('texture', timeout=60):
            code = guard.hidden(args, host, env, 'read', out)
        assert code == 0 and (out / 'read.json').is_file(), 'Native read failed; log retained.'
    finally:
        for name in copied:
            target = (host / name).resolve()
            assert target.is_relative_to((host / 'Content').resolve())
            assert sha(target) == pins[name], 'Unexpected host asset write; retain for investigation: ' + name
            assert sha(L / name) == pins[name], 'Production asset changed: ' + name
            target.unlink()
        write(out / 'protection.json', dict(productionUnchanged=True, hostCopiesRemoved=copied,
            bytesRemoved=sum((L / n).stat().st_size for n in copied), personalSaveAccessed=False))
    result = read(out / 'read.json')
    assert result['inputs']['BASE_COLOR'] and result['inputs']['ROUGHNESS'] and result['inputs']['METALLIC']
    print({'normalInput': result['inputs']['NORMAL'], 'scales': result['scales'],
           'nativeExecuted': True, 'readOnly': True, 'report': str(out / 'read.json')})


if __name__ == '__main__':
    main()
