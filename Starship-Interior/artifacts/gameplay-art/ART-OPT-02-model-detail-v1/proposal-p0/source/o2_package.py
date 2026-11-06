# ART-OPT-02 (Claude): writes SHA256SUMS.txt over the proposal. Before that it re-reads ArtRequests (top must still be MAIN378 - read
# 2026-11-06 - and no OPT-02 receipt may exist) and re-hashes the sources recorded in data/strut.json. Read the new MAIN first if this fails.
# Usage: python o2_package.py <游戏 root> <proposal dir>
import sys, os, json, hashlib, re
ROOT, P = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
UL = os.path.join(ROOT, 'Starship-Unreal-Lab'); heads = [l for l in open(os.path.join(UL, 'Docs', 'ArtRequests.md'), encoding='utf-8').read().splitlines() if l.startswith('## ')]
assert heads[0].startswith('## MAIN378'), heads[:1]
assert not [f for f in os.listdir(os.path.join(UL, 'Docs', 'ArtContracts')) if re.search(r'OPT-02', f)], 'an OPT-02 receipt exists: read it first'
S = json.load(open(os.path.join(P, 'data', 'strut.json'), encoding='utf-8'))
for k, v in [('fbx', S['sources']['fbx']), ('manifest', S['sources']['manifest'])] + list(S['sources']['frames'].items()): assert sha(os.path.join(ROOT, v['path'])) == v['sha256'], k
files = sorted(os.path.relpath(os.path.join(dp, f), P).replace('\\', '/') for dp, _, fs in os.walk(P) for f in fs if f != 'SHA256SUMS.txt')
assert files == ['README.md', 'data/canopy-dump.json', 'data/strut.json', 'logs/dump.log', 'logs/dump13.log', 'o2-01-驾驶座窗柱提案.png',
                 'source/o2_analyse.py', 'source/o2_board.py', 'source/o2_dump.py', 'source/o2_package.py'], files
open(os.path.join(P, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(P, f)), f) for f in files))
print('O2_PACKAGE files', len(files) + 1, 'SHA256SUMS', sha(os.path.join(P, 'SHA256SUMS.txt')))
