# ART-OPT-03 (Claude): re-checks the task identity (ArtRequests top MAIN377, receipt nextAuthor output) and the source SHAs recorded in
# data/sources.json, then writes SHA256SUMS.txt over <work>. If a newer MAIN appears: read it first, then update this check.
# Usage: python o3c_package.py <游戏 root> <work dir>
import sys, os, json, hashlib
ROOT, W = sys.argv[1:3]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
AR = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md'); heads = [l for l in open(AR, encoding='utf-8').read().splitlines() if l.startswith('## ')]
assert heads[0].startswith('## MAIN377') and heads[1].startswith('## MAIN376'), heads[:2]
S = json.load(open(os.path.join(W, 'data', 'sources.json'), encoding='utf-8'))
assert S['artRequests']['top'] == heads[0][3:] and S['result'] == '无需改动'
for s in S['sourceIdentities'] + list(S['supplementary'].values()): assert sha(os.path.join(ROOT, s['path'])) == s['sha256'], s['path']
assert sha(os.path.join(ROOT, S['receipt']['path'])) == S['receipt']['sha256']
files = sorted(os.path.relpath(os.path.join(dp, f), W).replace('\\', '/') for dp, _, fs in os.walk(W) for f in fs if f != 'SHA256SUMS.txt')
assert files == ['README.md', 'data/sources.json', 'o3-样式职责对照.png', 'source/o3c_build.py', 'source/o3c_package.py'], files
open(os.path.join(W, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(W, f)), f) for f in files))
print('O3C_PACKAGE files', len(files) + 1, 'SHA256SUMS', sha(os.path.join(W, 'SHA256SUMS.txt')))
