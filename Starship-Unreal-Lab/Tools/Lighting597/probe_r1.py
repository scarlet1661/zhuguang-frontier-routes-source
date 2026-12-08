import sys
from pathlib import Path
import probe as p
p.E=p.E/'r1';p.P=Path(__file__).with_name('observer_r1.inl')
old_identity=p.identity
p.identity=lambda:dict(old_identity(),revisionDriver=p.ref(Path(__file__)),purpose='Report first unplanned change; original assertions retained.')
if sys.argv[1]=='prepare':p.prepare()
elif sys.argv[1]=='build':p.build()
elif sys.argv[1]=='capture':p.capture()
else:raise ValueError(sys.argv[1])
