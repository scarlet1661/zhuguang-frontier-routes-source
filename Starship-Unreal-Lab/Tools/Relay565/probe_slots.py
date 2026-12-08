"""Read the failed isolated import without changing any asset."""
from import_main import *
def main():
    out=E/'slot-diagnosis';assert not out.exists()
    spec=importlib.util.spec_from_file_location('guard565',L/'Tools/World279/native.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.idle(H);deps=read(E/'native-main/dependencies.json');made=[]
    partial={p.relative_to(H).as_posix():sha(p) for p in (H/'Content/World428/Finish565').rglob('*.uasset')}
    write(out/'before.json',partial)
    try:
        for n,h in deps.items():
            assert sha(L/n)==h
            p=H/n
            if not p.exists():p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((L/n).read_bytes());made.append(n)
            else:assert sha(p)==h
        env=dict(os.environ,WF561_LAB=str(L),WAYFARER_COMMANDLET='1',PYTHONDONTWRITEBYTECODE='1')
        args=[str(g.base.ENGINE/'Binaries/Win64/UnrealEditor-Cmd.exe'),str(H/'HostProject.uproject'),'-run=pythonscript','-script='+str(Path(__file__).with_name('probe_slots_native.py')),*g.FLAGS]
        with reserve('texture',timeout=60):assert g.hidden(args,H,env,'probe',out)==0
        print(json.dumps(read(out/'slots.json'),ensure_ascii=False))
    finally:
        assert all(sha(H/n)==h for n,h in partial.items())
        for n in made:
            p=H/n;assert p.resolve().is_relative_to(H.resolve()) and sha(p)==deps[n];p.unlink()
        write(out/'protection.json',dict(unchanged=True,removedDependencyCopies=len(made)))
if __name__=='__main__':main()
