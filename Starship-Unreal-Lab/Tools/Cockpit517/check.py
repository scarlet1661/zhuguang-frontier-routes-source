"""P22 receive and changed-data review; frozen author checker errata stay external."""
import subprocess,sys
from common import *

def main():
    assert sha(CP)=='443b8ece8607b933fad7438e5c2fee712b6023d69e0684d51a55cfae8b47a2f7'
    assert sha(P/'SHA256SUMS.txt')=='7586ad85164104f6cd97a4cdfafb0144b2e58a17c866cd1f4f80a2fa0733cd96'
    E.mkdir(parents=True,exist_ok=True)
    checker=SHIP/'source-p22-cockpit-surfaces/p22_check.py'
    report=E/'author-check.json';assert not report.exists()
    subprocess.run([sys.executable,'-B','-X','utf8',str(checker),str(P),str(report)],
        check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    r=read(report)
    for name in ('passed','sha256sumsVerified','sourceMeshSha','sameRecordTree',
                 'onlyUVMapArraysChanged','changedTexelsInsideDeclaredMask',
                 'aoChangesOnlyInMask','normalCopyIdenticalToP8','movedFacesAllInAllowedPieces'):
        assert r[name] is True,name
    assert r['movedFaces']==132 and r['changedTexelsUnderUnmovedFaceUVBoxes']==0
    assert all(r['textures']['T_C03_Interior_'+n+'.png']['changedTexels']==v for n,v in [('BC',50833),('ORM',50833),('N',0)])
    assert all(v['mode']=='RGB' and v['size']==[2048,2048] for v in r['textures'].values())
    assert r['authorFlags']==dict(installed=False,unrealVerified=False,gpuVerified=False)
    current=read(L/'Content/Vessels/C03/bindings.json')
    row=next(x for x in current['scene']['meshes'] if x['id']=='SM_C03_Interior')
    assert row['path'].split('.')[0]==OLD
    write(E/'cpu-review.json',dict(passed=True,packageSHA256SUMS=sha(P/'SHA256SUMS.txt'),
        sourceHashes={str(CP):sha(CP),str(checker):sha(checker)},
        candidateSHA256=sha(P/'fbx/SM_C03_Interior.fbx'),authorReportSHA256=sha(report),
        geometryRecordsUnchanged=True,protectedUvAndSamplingUnchanged=True,
        movedFaces=132,changedTexels=50833,normalReused=True,
        corrections=['Normal copy is byte-identical; do not import it.',
                     'Explicitly checked AO/normal booleans omitted from the author aggregate.'],
        unrealVerified=False,gpuVerified=False,installed=False))
    print('P22 changed-data checks passed; native import and visual comparison pending.')
if __name__=='__main__':main()

