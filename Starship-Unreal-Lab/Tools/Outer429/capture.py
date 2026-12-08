"""Ordinary new-region client: reuse the complete four-frame/cross-process fixture."""
import ctypes,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];E=LAB/'Automation/Evidence/Outer429';OUT=E/'normal'
sys.path.insert(0,str(LAB/'Tools'))
from Session370 import capture as core
from Outer425.capture import SHOTS,seed

def run(height):
    ctypes.windll.kernel32.SetErrorMode(0x8003);core.OUT=E/'terminal';core.SHOTS=SHOTS;core.native_identity=seed
    result=core.capture(height,normal=OUT)
    if result.get('deferred'):return result
    a=core.read(core.OUT/f'shipping/{height}/phase-125.json')['presentationMetrics']
    b=core.read(core.OUT/f'shipping/{height}/phase-126.json')['presentationMetrics']
    assert a['passed'] and b['passed'] and a['flightHandoff'] and b['transactionRecovery'] and a['finalState']==b['loadedState']
    expected={'outer_hub':41,'belt_mine':32,'silent_relay':32}
    for row in a['samples']+b['samples']:
        art=row['outerArt'];site=row['state']['flight']['dock']
        assert art['ready'] and not art['candidateOnly'] and art['instances']==105
        assert art['visible']==art['contacts']==expected[site]
    core.write(OUT/f'outer{height}.json',dict(result,resolution=[height*16//9,height],output=str(core.OUT/f'shipping/{height}'),
        normalEntry=a['normalEntry'] and b['normalEntry'],transactionRecovery=True,flightHandoff=True,crossProcessFreight=True,ordinaryArtStartup=True))
    return dict(passed=True,height=height,pictures=4)

if __name__=='__main__':print(run(int(sys.argv[1])))
