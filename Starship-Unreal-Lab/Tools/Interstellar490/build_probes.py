from pathlib import Path
H=Path(__file__).parent;L=H.parents[1]
s=(L/'Tools/Interstellar488/probes.cpp').read_text('utf-8')
a=s.index('    FRun F(Root/TEXT("save_manufacture"))')
s=s[:a].replace('WF488','WF490').replace('MAIN488','MAIN490').replace('JUMP488','TRADE490')
s=s.replace('#include "WayfarerManufacturingPanel.h"','#include "WayfarerManufacturingPanel.h"\n#include "WayfarerTradePanel.h"')
s=s.replace('bool WriteOk=true;','bool WriteOk=true,RejectDock=false;')
s=s.replace('if(!WriteOk)return false;++Writes;','if(!WriteOk||(RejectDock&&S(M(D,"flight"),"dock")==TEXT("industrial_exchange")))return false;++Writes;')
s=s.replace('Actual manufacturing panel/session/storage and Gameplay navigation in synthetic fixtures. No Slate, physical scene or GPU.',
    'Actual trade panel, cargo model, navigation, SaveStore and ledger in a synthetic two-system roundtrip. No world scene or GPU.')
s+=(H/'probes-body.inl').read_text('utf-8')
(H/'probes.cpp').write_text(s,encoding='utf-8',newline='\n')
print('MAIN490 economic probes prepared')
