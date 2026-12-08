"""One unmodified-production comparison for the unexpected legacy aggregate failures."""
from pathlib import Path
p=Path(__file__).parent
s=(p/'verify.py').read_text('utf8')
a=s.index('    resumed=Path(');b=s.index("    backup=out/'host-rollback'",a)
s=s[:a]+s[b:]
a=s.index("        for row in candidate['changes']:");b=s.index('        cargoAudit=',a)
s=s[:a]+s[b:]
s=s.replace('changes[harness]=code','changes[harness]=template.read_bytes()')
a=s.index("            for phase in ((");b=s.index('            cargo=host/',a)
s=s[:a]+s[b:]
a=s.index("                cargoResult=read(out/'k01-oracle.json')");b=s.index('            finally:',a)
s=s[:a]+"                assert result in (0,1),'Baseline did not finish normally'\n"+s[b:]
a=s.index("    write(E/'native-current.json'");b=s.index("if __name__==",a)
s=s[:a]+'''    write(E/'baseline-current.json',dict(task='MAIN451',completed=True,folder=str(out),productionSourceHashes=hashes,hostRestored=True,personalSaveAccessed=False,gameplaySource='Unmodified current MAIN448; only no-listen guard in audit harness'))
    print('Unmodified cargo baseline recorded and host restored.',flush=True)
'''+s[b:]
(p/'baseline.py').write_bytes(s.encode())
