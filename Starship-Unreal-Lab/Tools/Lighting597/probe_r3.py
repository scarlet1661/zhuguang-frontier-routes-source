import sys
from pathlib import Path
import probe as p
p.E=p.E/'r3';p.P=Path(__file__).with_name('observer_r3.inl')
old_identity=p.identity
p.identity=lambda:dict(old_identity(),revisionDriver=p.ref(Path(__file__)),purpose='Fixed workbay geometry/photometry protected; normal camera-owned torch and celestial backdrop movement is not a model edit.')
if sys.argv[1]=='prepare':
    p.prepare()
    from Workflow import plan
    p.write(p.E/'scope-plan.json',plan.create([str(x.relative_to(p.L)) for x in (Path(__file__),Path(p.__file__),p.P)],task='MAIN597',test_only=True,impacts=['audit','visual'],surfaces=2,scope_review=p.identity()['scope']))
elif sys.argv[1]=='build':p.build()
elif sys.argv[1]=='capture':p.capture()
else:raise ValueError(sys.argv[1])
