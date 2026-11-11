# ART-UI-13 ship specialization staging-p0 (Claude, MAIN436): packaging. Builds <package>.building from the work dir and this source dir, writes
# field-mapping.json, README.md, manifest.json and SHA256SUMS.txt, verifies, renames. Refuses to overwrite. Re-reads the top of ArtRequests first.
# Usage: python sp_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'specialization.json')); CK = jl(os.path.join(W, 'specialization-check.json')); CON = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-13-ship-specialization-main436.json'))
assert os.path.normcase(os.path.abspath(PKG)) == os.path.normcase(os.path.abspath(os.path.join(ROOT, *CON['deliverable'].split('/')))) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'MAIN436' in top or 'ART-UI-13' in top, 'the top MAIN section changed: read it again\n' + top[:400]
for rel, h in CON['sourceHashes'].items(): assert sha(os.path.join(LAB, *rel.split('/'))) == h, ('installed source changed since the contract', rel)
assert CK['passed'] == CK['total'] and not CK['errors'] and all(v is None for p in D['fixture']['profiles'].values() for v in p.values()) and D['fixture']['credits'] is None
for d in ('frames/720', 'frames/1080', 'layouts', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
FR = ['k01-select-freight', 'k02-quote-cold-chain', 'k03-installed-cold-chain']
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == [f + '.png' for f in FR]
    for f in FR: p = os.path.join(W, 'frames', str(r), f + '.png'); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f + '.png'))
for f in ('hold-freight.svg', 'hold-cold-chain.svg'): shutil.copyfile(os.path.join(W, 'layouts', f), os.path.join(BLD, 'layouts', f))
for f in ('specialization-sample.html', 'specialization.json', 'specialization-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['fixture.json', 'sp_prep.py', 'sp_layout.py', 'sp_build.py', 'specialization.template.html', 'sp_shots.js', 'sp_package.py', 'README-p0.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
shutil.copyfile(os.path.join(HERE, 'fixture.json'), os.path.join(BLD, 'fixture.json')); S = D['source']; at = lambda k: '%s:%d' % (S[k]['file'].split('/')[-1], S[k]['line'])
jd({'schema': 'ui13-p0-field-mapping/1', 'rule': 'status "installed" = drawn from the installed source at the stated line, same wording; "planned" = an engineering-pending field of fixture.json, null today, its row hidden while null; "proposal" = wording or structure proposed by the author, to be accepted or replaced',
    'fixture': {'file': 'fixture.json', 'everyPlannedFieldNull': True, 'credits': None, 'note': 'fill a field and rebuild (sp_prep, sp_build): the row appears; nothing else changes'},
    'page': [{'element': 'tabs 航行 F1 / 靠港 F2 / 作业 F3, left list 交易 … 补给 with keys 1–6', 'status': 'installed', 'source': at('navSections')},
             {'element': '升级 list: 货舱扩容 / 隔热增强 / 可靠性提升 with "N / 2"', 'status': 'installed', 'source': [at('refitNames'), at('refitCaption')], 'note': 'three independent upgrades; not exclusive profiles'},
             {'element': 'detail of an installed upgrade: 容量 a → b U | 故障升温 a → b °C/s | 常规故障率 a% → b%, 价格', 'status': 'installed', 'source': [at('rowCapacity'), at('rowWarm'), at('rowFault'), at('rowPrice'), at('upgradePrice'), at('capacity'), at('warmRate'), at('faultChance')], 'note': '安装后余额 is hidden because the fixture gives no credits; 查看价格 on these rows is the installed flow and is not part of this sample'},
             {'element': 'sub-heading 专长 and the two rows 通用货运 / 冷链运输 in the same list', 'status': 'proposal', 'labelsFrom': 'contract directions[].label'},
             {'element': 'mark 已安装 on the installed profile row (said once; the detail does not repeat it)', 'status': 'proposal', 'field': 'installedProfile (fixture / save)'}],
    'profileRows': [{'row': '可用货位', 'status': 'planned', 'field': 'payloadCapacityU', 'whenNull': '通用货运: 增加; 冷链运输: 减少 (direction only)', 'whenFilled': '"<现装容量> → <value> U" before the install, "<value> U" after; 现装容量 = 24 + 4 × holdLevel (' + at('capacity') + ')'},
                    {'row': '冷藏容错 / 故障升温', 'status': 'planned', 'field': 'failureWarmRateCPerSec', 'whenNull': '冷链运输: 冷藏容错 提高; 通用货运: 冷藏容错 无加成', 'whenFilled': '故障升温 "<现装值> → <value> °C/s" (installed label and unit, ' + at('rowWarm') + '); a value equal to the installed one keeps 冷藏容错 无加成'},
                    {'row': '配件', 'status': 'planned', 'field': 'installPartsU', 'whenNull': 'hidden', 'whenFilled': '"<value> U"'},
                    {'row': '价格', 'status': 'planned', 'field': 'installPriceCR', 'whenNull': 'hidden; confirming changes no balance', 'whenFilled': 'installed row label (' + at('rowPrice') + ')'},
                    {'row': '安装后余额', 'status': 'planned', 'field': 'credits and installPriceCR', 'whenNull': 'hidden', 'whenFilled': 'installed row label (' + at('rowAfter') + ')'},
                    {'row': 'order of rows', 'status': 'proposal', 'value': 'the benefit first, then the cost, then 配件 / 价格 / 安装后余额'}],
    'actions': [{'element': '查看价格 → 确认安装 / 取消报价', 'status': 'installed wording', 'source': [at('viewPrice'), at('confirmOrRetry'), at('cancelQuote')], 'note': 'picking another list row closes the quote (' + at('refitPickClosesQuote') + ')'},
                {'element': 'failed write: the quote stays, 确认安装 becomes 重试安装, alert in the notice slot', 'status': 'installed behaviour', 'source': [at('failedWriteKeepsQuote'), at('confirmOrRetry')]},
                {'element': 'alert text 改装未保存，余额和配置未变。', 'status': 'proposal', 'installedText': S['unsavedAlert']['text'], 'source': at('unsavedAlert'), 'why': 'a profile has no level; the installed sentence says 等级'},
                {'element': '改装余额不足。 beside a disabled 查看价格', 'status': 'installed wording', 'source': at('quoteFunds'), 'shownWhen': 'credits and installPriceCR are filled and credits < price'},
                {'element': 'the other profile after an install', 'status': 'planned', 'field': 'switchAllowed', 'whenNull': 'its two rows only, no action and no reason', 'true': 'the same 查看价格 flow', 'false': 'one line "已安装<名称>，不能换装。" (proposal wording), no button'},
                {'element': 'no notice after a successful install', 'status': 'proposal', 'why': 'the list row changes to 已安装; the installed upgrades do raise a notice, engineering may keep that habit'}],
    'notShown': {'profileId': 'internal id, never drawn', 'compatibility': 'relation to 货舱扩容 / 隔热增强 / 可靠性提升 and to each other: no row until engineering defines it'},
    'layouts': {'files': ['layouts/hold-freight.svg', 'layouts/hold-cold-chain.svg'], 'installedFacts': [at('bayCapacity'), at('bayInstalled')], 'proposal': 'the cold-chain equipment takes the place of bay 5; position and size are engineering-pending'},
    'installedSource': D['sourceFiles'], 'anchors': S}, os.path.join(BLD, 'field-mapping.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-UI-13-ship-specialization-v1/staging-p0', 'task': 'MAIN436 K-01 two-profile choice: clickable draft on the installed F2 升级 page; backup: two 2D hold layout diagrams', 'contract': D['contract'], 'gameplayEnabled': False,
    'sample': 'specialization-sample.html', 'fixture': 'fixture.json', 'plannedFieldsNull': '14 / 14', 'frames': {'720': [f + '.png' for f in FR], '1080': [f + '.png' for f in FR]}, 'layouts': ['hold-freight.svg', 'hold-cold-chain.svg'],
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'installedSourceSha256': D['sourceFiles'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'video': False, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
for l in open(os.path.join(BLD, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(BLD, f.replace('/', os.sep))) == h
os.rename(BLD, PKG); print('SP_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
