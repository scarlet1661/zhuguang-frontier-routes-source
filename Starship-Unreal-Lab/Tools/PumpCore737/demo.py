"""Prepare a resumable, separate cold-cargo voyage before its known C-02 fault."""
import ctypes
import json
from pathlib import Path

from client import LAB, OUT, game


def main():
    evidence = game.read(OUT/'720/captures.json')
    assert not evidence['testOnly'] and game.read(OUT/'reload/phase-110.json')['passed']
    # Use the BLAKE3 implementation supplied with this Unreal installation.
    path = game.engine.parents[1]/'Binaries/DotNET/UnrealBuildTool/runtimes/win-x64/native/blake3_dotnet.dll'
    hash_buffer = ctypes.CDLL(str(path)).blake3_hash
    hash_buffer.argtypes = [ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p]
    hash_buffer.restype = None

    def checksum(payload):
        data=payload.encode('utf8')
        digest=ctypes.create_string_buffer(32)
        hash_buffer(data,len(data),digest)
        return digest.raw.hex()

    actual=game.read(OUT/'720/campaign-unreal.json')
    assert actual['version']==26 and checksum(actual['payload'])==actual['blake3']
    text=(OUT/'720/stocked.json').read_text(encoding='utf-8-sig')
    state=json.loads(text)
    assert state['voyage']['plan']=='pump' and state['voyage']['event']=='none'
    assert state['flight']['dock']=='haven' and state['economy']['pump_cores']==1
    assert state['contract_terms']['cold'] and state['state_schema']==17
    target=OUT/'试玩/独立档/Saved/WayfarerRuntime/campaign-unreal.json'
    target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():
        with target.open('x',encoding='utf8') as handle:
            json.dump(dict(engine='unreal',version=26,payload=text,blake3=checksum(text)),handle,ensure_ascii=False)
    program=Path(game.read(OUT/'normal/static.json')['exe'])
    assert program.is_file() and game.digest(program)==evidence['clientSha256']
    game.write(OUT/'试玩/入口.json',dict(exe=str(program),profile=str(OUT/'试玩/独立档'),seedSHA256=game.digest(OUT/'720/stocked.json'),
               suppliedBatches=state['contract_terms']['batches'],dock='haven',initialStock=1,initialCredits=state['credits']))


if __name__=='__main__':
    main()
