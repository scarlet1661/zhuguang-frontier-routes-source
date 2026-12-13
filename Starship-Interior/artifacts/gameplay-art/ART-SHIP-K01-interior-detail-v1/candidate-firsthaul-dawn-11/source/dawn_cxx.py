# ZG-K01-FIRSTHAUL-DAWN-11: compiles the real WFBerth::Batch / Metal::pad (copied at run time from the crossing81
# fixture, read only) together with dawn.inl as delivered, runs dawnDrydock outside the engine against ue_stub.h and
# returns every triangle. Author-side only: local MSVC, a temporary directory that is removed afterwards, no engine,
# no editor, no client. Passing here does not prove an engine build.
import os, re, shutil, subprocess, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.dirname(HERE)
ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..', '..', '..'))
FIXTURE = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'K01FirstHaul', 'crossing81-fixture', 'selection', 'WayfarerHangarSigns.cpp')
VS = r'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC'
KIT = r'C:\Program Files (x86)\Windows Kits\10'

MAIN = r'''
int main(){
    static WFBerth::Metal Set;
    WFBerth::dawnDrydock(Set);
    FILE* f = nullptr; fopen_s(&f, "%s", "wb"); if(!f) return 2;
    for(int s = 0; s < WFBerth::Count; s++){
        const auto& B = Set.Sections[s];
        for(int i = 0; i + 2 < B.Face.Num(); i += 3){
            int32 head[2] = {0, s}; fwrite(head, 4, 2, f);
            for(int k = 0; k < 3; k++){ const FVector& P = B.Vertex[B.Face[i + k]]; double q[3] = {P.X, P.Y, P.Z}; fwrite(q, 8, 3, f); }
        }
    }
    fclose(f);
    return 0;
}
'''


def between(text, a, b):
    i = text.index(a); return text[i:text.index(b, i)]


def env():
    msvc = os.path.join(VS, sorted(os.listdir(VS))[-1]); inc = os.path.join(KIT, 'Include'); sdk = sorted(os.listdir(inc))[-1]
    e = dict(os.environ)
    e['INCLUDE'] = ';'.join([os.path.join(msvc, 'include')] + [os.path.join(inc, sdk, k) for k in ('ucrt', 'shared', 'um')])
    e['LIB'] = ';'.join([os.path.join(msvc, 'lib', 'x64')] + [os.path.join(KIT, 'Lib', sdk, k, 'x64') for k in ('ucrt', 'um')])
    return os.path.join(msvc, 'bin', 'Hostx64', 'x64', 'cl.exe'), e


def run(text=None):
    """-> (slot per triangle, triangles (n,3,3), compiler log, fixture facts); raises if the unit fails to compile or run"""
    fx = open(FIXTURE, encoding='utf-8').read().replace('\r\n', '\n')
    kit = between(fx, 'using V2=FVector2D;', '    UProceduralMeshComponent* mount(') + '};\n'
    facts = {'fixture_bytes': os.path.getsize(FIXTURE), 'relayEquipment_definitions': len(re.findall(r'^UPrimitiveComponent\* relayEquipment\(', fx, re.M)),
             'dawnDrydock_already_in_fixture': 'dawnDrydock' in fx, 'names_starting_dawn_in_fixture': sorted(set(re.findall(r'\bdawn\w*', fx)))}
    new = text if text is not None else open(os.path.join(OUT, 'dawn.inl'), encoding='utf-8').read()
    cl, e = env(); tmp = tempfile.mkdtemp(prefix='dawn11-')
    try:
        shutil.copy(os.path.join(HERE, 'ue_stub.h'), tmp); binp = os.path.join(tmp, 'new.bin')
        with open(os.path.join(tmp, 'new.cpp'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('#include "ue_stub.h"\nnamespace WFBerth {\n' + kit + new + '\n}\n' + MAIN % binp.replace('\\', '/'))
        p = subprocess.run([cl, '/nologo', '/std:c++20', '/EHsc', '/O1', '/W4', '/we4456', '/we4457', '/we4458', '/we4459', '/utf-8', 'new.cpp', '/Fe:new.exe'],
                           cwd=tmp, env=e, capture_output=True, text=True, errors='replace', creationflags=0x08000000)
        log = re.sub(r'\s+', ' ', (p.stdout + p.stderr).strip())
        if p.returncode:
            raise RuntimeError('compile failed:\n' + (p.stdout + p.stderr))
        q = subprocess.run([os.path.join(tmp, 'new.exe')], cwd=tmp, capture_output=True, creationflags=0x08000000)
        if q.returncode:
            raise RuntimeError('run failed %d' % q.returncode)
        raw = open(binp, 'rb').read(); n = len(raw) // 80
        rec = np.frombuffer(raw, dtype=np.dtype([('fn', '<i4'), ('slot', '<i4'), ('p', '<f8', (3, 3))]), count=n)
        return rec['slot'].copy(), rec['p'].copy(), log, facts
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    slot, tris, log, facts = run(); print(log or '(no compiler messages)'); print(len(slot), 'triangles', facts)
