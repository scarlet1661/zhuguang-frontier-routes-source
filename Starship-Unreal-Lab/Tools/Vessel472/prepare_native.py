"""Specialize the already exercised P7 importer for four P8 meshes and one shared slot."""
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent
def replace(s,a,b):
    assert a in s,a
    return s.replace(a,b)
s=(L/'Tools/Vessel471/native.py').read_text('utf8')
s=s.replace('P7','P8').replace('471','472').replace('C03Exterior','C03Interior').replace('C03_Exterior','C03_Interior').replace('candidate-p7-exterior-material','candidate-p8-interior-material')
s=replace(s,"F+'/Materials/'+s['instance']","(s['instance'] if s['instance'].startswith('/Game/') else F+'/Materials/'+s['instance'])")
s=replace(s,"rollback=json.loads((P/'data/rollback.json').read_text('utf-8-sig'))['targetedReplacement']","rollback=json.loads((L/'Automation/Evidence/Vessel472/rollback-normalized.json').read_bytes())['targetedReplacement']")
# Native corner normals/positions are checked below; CPU receipt separately proves UV1 unchanged.
(T/'native.py').write_text(s,'utf8')
s=(L/'Tools/Vessel471/import.py').read_text('utf8').replace('471','472').replace('P7','P8').replace('C03Exterior','C03Interior').replace('candidate-p7-exterior-material','candidate-p8-interior-material')
s=replace(s,"E=ROOT/('native-r2' if '--resume' in sys.argv else 'native')","E=ROOT/'native'")
a=s.index("if '--resume' in sys.argv:");b=s.index("assert not E.exists()",a);s=s[:a]+s[b:]
s=replace(s,"read(P/'data/rollback.json')['targetedReplacement']","read(ROOT/'rollback-normalized.json')['targetedReplacement']")
(T/'import.py').write_text(s,'utf8')
import ast
for n in ('native.py','import.py'):ast.parse((T/n).read_text('utf8'))
print('P8 import prepared; Interior screen slot uses exact shared path.')
