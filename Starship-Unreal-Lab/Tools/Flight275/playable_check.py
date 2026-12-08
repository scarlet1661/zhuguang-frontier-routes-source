"""Reuse fixed flight phases on the freshly built normal playable executable."""
import importlib.util,sys
from pathlib import Path
sys.dont_write_bytecode=True
import playable
spec=importlib.util.spec_from_file_location('flight274check',playable.candidate.TOOLS/'Mining274/flight.py')
check=importlib.util.module_from_spec(spec);spec.loader.exec_module(check)
check.PREVIEW=playable.OUT;check.OUT=playable.OUT;check.DEST=playable.DEST;check.paths=playable.paths
if __name__=='__main__':
    assert sys.argv[1:] == ['1080']
    check.main()
    p=playable.OUT/'flight1080.json';r=playable.read(p)
    r.update(task='MAIN275',source='fresh normal playable275; phases28/29 inherited accelerated visual checks')
    playable.write(p,r);playable.write(Path(r['output'])/'status.json',r)
