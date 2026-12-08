from pathlib import Path
HERE=Path(__file__).parent
p=HERE/'candidate/Private/WayfarerCargo.cpp';s=p.read_text(encoding='utf8')
old='EntryOpening=K.Door;return;'
assert s.count(old)==1;s=s.replace(old,'EntryOpening=K.Door;Platform=K.Platform;DeckFlaps=K.DeckFlaps;GroundFlap=K.GroundFlap;return;')
# Every track closes the rig at its common time-zero park; no hidden idle lift jump.
s=s.replace('GateHeight=EntryOpening=0;', 'GateHeight=EntryOpening=0;Platform=DeckFlaps=GroundFlap=0;')
p.write_text(s,encoding='utf8',newline='\n')
