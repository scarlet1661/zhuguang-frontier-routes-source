"""Package the station-only capture as a static HDR cube in the isolated host."""
import os
import struct
from pathlib import Path

import numpy as np
from canopy_local657 import L, game, normal, observe_stop_request, out, read, ref, reserve, table, write

folder = out / 'station/static'
source = out / 'station/hdr'
material = '/Game/Wayfarer/Canopy657/M_HavenDockGlass'
texture = '/Game/Wayfarer/Canopy657/T_HavenDockEnvironment'


def dds():
    size = 512
    header = [124, 0x100F, size, size, size * 8, 0, 1] + [0] * 11
    header += [32, 4, int.from_bytes(b'DX10', 'little'), 0, 0, 0, 0, 0]
    header += [0x1008, 0xFE00, 0, 0, 0]
    raw = bytearray(b'DDS ' + struct.pack('<31I', *header))
    raw.extend(struct.pack('<5I', 10, 3, 4, 1, 0))  # RGBA16F, 2D cube, one cube
    faces = []
    for i in range(6):
        file = source / f'face-{i}.rgba16f'
        pixels = np.fromfile(file, '<f2').reshape(size, size, 4)
        assert np.isfinite(pixels[:,:,:3]).all() and pixels[:,:,:3].max() > 0
        pixels[:,:,3] = 1
        raw.extend(pixels.tobytes())
        faces.append(ref(file))
    target = folder / 'T_HavenDockEnvironment.dds'
    if target.exists():
        assert target.read_bytes() == raw
    else:
        target.write_bytes(raw)
    return dict(dds=ref(target), faces=faces)


if __name__ == '__main__':
    observe_stop_request()
    folder.mkdir(exist_ok=True)
    inputs = dds()
    asset_script = Path(__file__).with_name('canopy_static657_asset.py')
    inputs['author'] = ref(asset_script)
    inputs['capture'] = ref(out/'station/1080/phase-108.json')
    for phase in ('stage', 'reopen'):
        receipt = folder / (phase+'.json')
        if receipt.exists():
            assert read(receipt)['inputs'] == inputs
            continue
        write(folder/'source.json', inputs)
        game.guard.idle(game.host)
        with reserve('texture'):
            game.run_tool([str(game.engine/'UnrealEditor-Cmd.exe'), game.project, '-run=pythonscript',
                           '-script='+str(asset_script), *game.guard.FLAGS], game.host, phase, folder,
                          dict(os.environ, WF657_LAB=str(L), WF657_PHASE=phase, WAYFARER_COMMANDLET='1'))
        assert read(receipt)['inputs'] == inputs
    assert read(folder/'stage.json') == read(folder/'reopen.json')
    write(folder/'asset.json', dict(asset=material, privateDependencies=[texture[6:]]))
    if not (folder/'bundle/files.json').exists():
        game.bundle(folder, Path(material[6:]), 'Canopy657StaticCook', assembly=read(Path(table['path'])))
    log = (folder/'bundle/cook.log').read_text('utf-8', errors='replace')
    assert 'Default Material will be used in game' not in log and "doesn't have a valid ShaderMap" not in log
    print('Static station cubemap and glass material cooked.')
