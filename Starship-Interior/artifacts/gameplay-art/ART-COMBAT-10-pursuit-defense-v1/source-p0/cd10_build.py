# ART-COMBAT-10 (Claude, MAIN405): build the clickable defense slice, the command / field bindings and the ballistic event map.
# Verifies the MAIN405 contract and its review, the six MAIN405 Shipping originals (read-only, referenced by relative path, never copied)
# and their receipts (the gun record behind each original must equal the fixture state it stands for), measures the hotspots on the
# originals, locates every cited source line and records the source identity against the MAIN405 install (and MAIN404).
# Writes work/defense.html and work/data/{snapshot-fixtures,bindings,event-map,layout,source-snapshot,missing-images,build-checks}.json.
# Usage: python cd10_build.py <source dir> <work dir> <游戏 root>
import sys, os, json, hashlib, time
import numpy as np
from PIL import Image
SRC, WORK, G = sys.argv[1:4]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p):
    b = open(p, 'rb').read(); return json.loads(b.decode('utf-16' if b[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'))
def jd(o, p): os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def rel(p): return os.path.relpath(p, G).replace('\\', '/')
SPEC, FIX = jl(os.path.join(SRC, 'cd10_spec.json')), jl(os.path.join(SRC, 'cd10_fixtures.json'))
RT = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/'
GA = 'Starship-Interior/artifacts/gameplay-art/'
CHECKS = []
def check(name, ok, detail=None): CHECKS.append({'name': name, 'ok': bool(ok), 'detail': None if ok else detail}); return ok
STATE = {s['id']: s for s in FIX['states']}
# ---------------------------------------------------------------- contract, review, originals, receipts
CON = jl(gp(SPEC['contract'])); CONSHA = sha(gp(SPEC['contract']))
check('contract MAIN405 with encounter:defend / encounter:cease', CON.get('task') == 'MAIN405' and set(CON['commands']) == {'encounter:defend', 'encounter:cease'}, CON.get('commands'))
REV = jl(gp(SPEC['contractReview']))
check('contract review: engineering completed, semantics unchanged, no author blocker, contract SHA as reviewed',
      REV.get('engineeringCompleted') and REV.get('contractSemanticsUnchanged') and REV.get('authorBlockers') == [] and REV['contract']['sha256'] == CONSHA, REV)
ORIG = jl(gp(SPEC['originals'])); ORIGSHA = sha(gp(SPEC['originals']))
check('originals index: MAIN405 Shipping, six images, no repaint', ORIG.get('task') == 'MAIN405' and ORIG.get('actualShipping') and len(ORIG['images']) == 6 and ORIG.get('authorPackageChanged') is False, ORIG.get('note'))
check('originals index SHA as listed in the contract review', REV['originals']['sha256'] == ORIGSHA, {'review': REV['originals']['sha256'], 'actual': ORIGSHA})
BASES, RECEIPT, MEAS = {}, {}, {}
RESULT = {0: 'none', 1: 'lost_contact', 2: 'patrol'}
for view, v in SPEC['views'].items():
    if view == 'source': continue
    for im in ORIG['images']:
        if im['state'] != v['original']: continue
        h = im['height']; ok = sha(im['path']) == im['sha256']; check('original %s %dp matches its SHA' % (v['original'], h), ok, im['path'])
        BASES.setdefault(view, {})[str(h)] = {'path': rel(im['path']), 'sha256': im['sha256'], 'rel': os.path.relpath(im['path'], WORK).replace('\\', '/')}
        # the gun record captured with this original must be the fixture state it stands for
        rp = gp(SPEC['receipt'].format(tier=h, phase=v['phase'])); R = jl(rp)['presentationMetrics']
        smp = next((s for s in R['samples'] if s['file'] == v['original'] + '.png'), None); st = STATE[v['state']]
        check('receipt %s %dp holds the sample' % (v['original'], h), smp is not None and R.get('passed') is True, rp)
        if smp is None: continue
        gun, inter = smp['gun'], smp['state']['voyage']['interception']; f = st['gun']
        if gun.get('rules') == 2:
            g = gun['gun']; same = {k: (g[k], f[k]) for k in ('authorized', 'arc', 'onAim', 'ammo', 'fired', 'hits', 'breaks', 'burstEnd') if g[k] != f[k]}
            if abs(g['breakRemaining'] - f['breakRemaining']) > .005: same['breakRemaining'] = (g['breakRemaining'], f['breakRemaining'])
            if len(g['rounds']) != f['rounds']: same['rounds'] = (len(g['rounds']), f['rounds'])
            if not f['defenseReady']: same['defenseReady'] = (True, f['defenseReady'])
        else:
            same = {} if (gun.get('rules') == 1 and not f['defenseReady'] and not f['authorized'] and f['ammo'] == 18 and f['fired'] == 0) else {'rules': gun.get('rules'), 'fixture': f}
        outc = RESULT.get(inter['pursuit']['result'], 'other')
        if outc != st['outcome']: same['outcome'] = (outc, st['outcome'])
        check('fixture %s equals the gun record behind %s %dp' % (v['state'], v['original'], h), not same, same)
        RECEIPT.setdefault(view, {})[str(h)] = {'path': rel(rp), 'sha256': sha(rp), 'phase': inter['phase'], 'result': outc, 'elapsed': gun.get('elapsed'),
                                               'gun': {k: gun['gun'][k] for k in ('authorized', 'arc', 'onAim', 'ammo', 'fired', 'hits', 'breaks', 'breakRemaining', 'burstEnd')} if gun.get('rules') == 2 else None,
                                               'roundsInFlight': len(gun['gun']['rounds']) if gun.get('rules') == 2 else 0, 'pursuitRules': gun.get('rules')}
        # hotspots: the measured control on the original must sit where the transparent hotspot is
        a = np.asarray(Image.open(im['path']).convert('RGB')).astype(int); s = h / 1080.
        for hs in v['hotspots']:
            x0, y0, x1, y1 = [int(round(c * s)) for c in hs['rect']]; pad = 8
            sub = a[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad]
            if view == 'firstShot': m = np.abs(sub - [255, 181, 71]).max(2) <= 10
            elif view == 'safe': m = np.abs(sub - [95, 211, 195]).max(2) <= 24
            else: m = (sub.mean(2) > 60) & (sub.mean(2) < 140)
            ys, xs = np.nonzero(m); bb = [int(xs.min()) + max(0, x0 - pad), int(ys.min()) + max(0, y0 - pad), int(xs.max()) + 1 + max(0, x0 - pad), int(ys.max()) + 1 + max(0, y0 - pad)] if len(xs) else None
            check('hotspot %s on %s %dp covers the measured control (within 2 px)' % (hs['id'], v['original'], h), bb and all(abs(p - q) <= 2 for p, q in zip(bb, [hs['rect'][0] * s, hs['rect'][1] * s, hs['rect'][2] * s, hs['rect'][3] * s])), {'measured': bb, 'hotspot': [c * s for c in hs['rect']]})
            MEAS.setdefault(view, {})['%s@%d' % (hs['id'], h)] = bb
        if view == 'firstShot' and h == 1080:
            MEAS['box'] = {'fillRow1': a[125, 340].tolist(), 'fillRow4': a[260, 340].tolist(), 'accent': a[150, 33].tolist(), 'belowBox': a[278, 340].tolist()}
            check('status box measured on the first-shot original: fill rows 1 and 4, closing accent', np.abs(a[125, 340] - SPEC['box']['fill']).max() <= 4 and np.abs(a[260, 340] - SPEC['box']['fill']).max() <= 4 and np.abs(a[150, 33] - SPEC['accentInk']['closing']).max() <= 4, MEAS['box'])
check('three original views x two tiers', len(BASES) == 3 and all(len(v) == 2 for v in BASES.values()), list(BASES))
for sid in ('T3', 'R0', 'T9'): check('state %s is drawn from an original' % sid, STATE[sid]['view'] in BASES and STATE[sid].get('measured'), STATE[sid]['view'])
check('every other state is an illustration (neutral plate)', all(s['view'] == 'neutral' and not s.get('measured') for s in FIX['states'] if s['id'] not in ('T3', 'R0', 'T9')), [s['id'] for s in FIX['states'] if s['view'] != 'neutral'])
NATIVE = RECEIPT['safe']['1080']['gun']
check('native run: three shots, zero hits, one evasion, load 18 -> 15, ended by Patrol', NATIVE['fired'] == 3 and NATIVE['hits'] == 0 and NATIVE['breaks'] == 1 and NATIVE['ammo'] == 15 and RECEIPT['safe']['1080']['result'] == 'patrol', NATIVE)
# ---------------------------------------------------------------- source lines and identity (installed MAIN405, previous MAIN404)
NEEDLES = {
 'Public/WayfarerFreightPursuit.h': ['bool DefenseReady=false;', 'WAYFARERRUNTIME_API bool RequestDefense(FState& State,bool Enabled);'],
 'Private/WayfarerFreightPursuit.cpp': ['bool WFFreightPursuit::RequestDefense(FState& S0,bool Enabled){', 'if(G.Authorized)return true;', 'if(G.Ammo<=0||WFPursuit::Separation(S0.Run)>3200.)return false;',
     'S0.DefenseReady=true;G.Authorized=true;S0.BurstEnd=FMath::Min(18,G.Fired+3);', 'G.Authorized=false;S0.BurstEnd=G.Fired;', 'FString WFFreightPursuit::DefenseStatus(const FState& S0){',
     'if(R.Gun.Fired>=Next.BurstEnd||R.Result!=WFPursuit::EResult::Pursuing)R.Gun.Authorized=false;', 'if(Data->Values.Num()!=(Defense?24:23)',
     'const bool Observed=!Hold&&S0.Run.Result==WFPursuit::EResult::Pursuing&&WFPursuit::Separation(S0.Run)<=3200.;',
     '{"outcome",Result==WFPursuit::EResult::Patrol?"patrol":Result==WFPursuit::EResult::LostContact?"lost_contact":"none"},'],
 'Private/WayfarerFreightDefense405.inl': ['bool ValidGun405(const FState& S){', 'Map GunRecord405(const FState& S){', 'bool ReadGun405(const Map& D,FState& S){'],
 'Private/WayfarerGameplayStellar.cpp': ['bool FWayfarerGameplay::RequestPursuitDefense(bool Enabled){', '!(External||Seated)||WFSecurity::Phase(Session.Data())!=TEXT("escape")||!PursuitSample(R)||!WFFreightPursuit::RequestDefense(R,Enabled))return false;',
     'Message=TEXT("自卫指令未保存，按 C 重试后重新下令。")', 'R.Run.Gun.Hits!=OldGun.Hits||R.Run.Gun.Breaks!=OldGun.Breaks'],
 'Private/WayfarerSessionStellar.cpp': ['bool FWayfarerSession::SetPursuitDefense(bool Enabled){', 'auto New=WFFreightPursuit::Record(Run);if(Json(New)==Json(M(E,"pursuit")))return true;'],
 'Private/WayfarerGameRuntime.cpp': ['if(Command==TEXT("encounter:defend")||Command==TEXT("encounter:cease")){'],
 'Private/WayfarerWorkbench298.inl': ['if(Bench==EBench::Helm&&In(Phase,{"decision","escape","await"})&&(!Pursuit404||PursuitHeld404)){', 'Line(Body,TEXT("已脱离截击艇"),21);',
     'Frame->AddSlot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(32,282)[', 'BenchButton(Id,Armed?TEXT("停止点射"):TEXT("自卫点射")', '!PursuitHeld404&&!G.Blocked()&&P.Run.Gun.Ammo>0&&(G.Seated||G.External)'],
 'Private/WayfarerClientHUD.cpp': ['Key+=FString::Printf(TEXT("|gun:%d:%d"),P.Run.Gun.Authorized,P.Run.Gun.Ammo==0);'],
 'Private/WayfarerPursuitHUD404.inl': ['if(!Active(G)||G.Blocked()||!G.Panel.IsEmpty()||G.Flight.SaveFailed', 'Text(FVector2f(48,119),V.Observed?TEXT("截击艇　")+V.Range:TEXT("目标位置不明"),21',
     'Box(FVector2f(32,110),FVector2f(326,164)', 'Text(FVector2f(48,236),V.Defense,18,FLinearColor(.84,.79,.61));', 'L.Opaque={{0,0,1920,165},{20,98,370,344}'],
 'Private/WayfarerInterceptor317.inl': ['if(Run.DefenseReady)PresentFreightGun405(Run);', 'void AWayfarerGameRuntime::PresentFreightGun405(const WFFreightPursuit::FState& S){',
     'const double Length=FMath::Min(28.,V0.Size()*(3.1-Shot.Remaining));'],
 'Private/WayfarerDefense405Audit.inl': ['Name=TEXT("defense-save-failed");', 'Name=TEXT("defense-first-shot");', 'Name=TEXT("defense-safe");', 'TEXT("retry cannot secretly execute refused defense")',
     'TEXT("pause freezes defense and rejects commands")', 'TEXT("second process keeps spent shot and airborne projectile")', 'TEXT("physical evasion precedes real escape endpoint")'],
 'Private/WayfarerPursuit.cpp': ['static void FireControl(FRun& Run, const FPursuitArena& Field, FRotator Heading)', 'const FVector Muzzle=Pivot+Mount.RotateVector(FVector(1.8,G.Fired%2?.095:-.095,0.));',
     'if(Hit)++Gun.Hits;', 'if(Wall||Hit||Shot.Remaining<=0)Gun.Rounds.RemoveAtSwap(I);', 'G.BreakVelocity=Side*125.;G.BreakRemaining=12.;++G.Breaks;break;'],
 'Public/WayfarerPursuit.h': ['struct FDefense {', 'enum class EResult : uint8 { Pursuing, LostContact, Patrol,']}
P405, P404 = jl(gp(SPEC['installedPlan']))['sourceHashes'], jl(gp(SPEC['previousPlan']))['sourceHashes']
SNAPSHOT = []
for f, ns in NEEDLES.items():
    p = gp(RT + f); L = open(p, encoding='utf-8').read().split('\n'); cur = sha(p); i5, i4 = P405.get('WayfarerRuntime/' + f), P404.get('WayfarerRuntime/' + f)
    rows = []
    for n in ns:
        hit = [i + 1 for i, l in enumerate(L) if n in l]; check('source line located: %s :: %s' % (f, n[:50]), hit, n); rows.append({'needle': n, 'lines': hit})
    state = ('installed MAIN405' + (' (unchanged since MAIN404)' if cur == i4 else ' (changed in MAIN405)' if i4 else ' (new in MAIN405)')) if cur == i5 else 'changed after the MAIN405 install (work tree)'
    check('source identity: %s is the installed MAIN405 file' % f, cur == i5, {'current': cur, 'installed': i5})
    SNAPSHOT.append({'path': RT + f, 'sha256': cur, 'installedMain405': i5, 'main404': i4, 'state': state,
                     'modified': time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p))), 'lines': rows})
def at(f, n): s = next(x for x in SNAPSHOT if x['path'] == RT + f); r = next(x for x in s['lines'] if x['needle'] == n); return {'path': s['path'], 'lines': r['lines'], 'sha256': s['sha256'], 'state': s['state']}
# ---------------------------------------------------------------- packages for the event map
PKG = {'GP008': GA + 'ART-GP-008-combat-feedback-v1/staging-p1', 'GP010-socket': GA + 'ART-GP-010-K01-defense-grey-v1/staging-p1-socket-fix',
       'GP007-P2': GA + 'ART-GP-007-interceptor-visual-v1/staging-p2', 'COMBAT-01-P1': GA + 'ART-COMBAT-01-visual-integration-v1/staging-p1'}
def pkgfile(k, f):
    S = {l.split('  ', 1)[1]: l.split('  ', 1)[0] for l in open(gp(PKG[k] + '/SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
    h = sha(gp(PKG[k] + '/' + f)); check('package file listed with the same SHA: %s/%s' % (k, f), S.get(f) == h, {'listed': S.get(f), 'actual': h})
    return {'path': PKG[k] + '/' + f, 'sha256': h, 'packageSums': sha(gp(PKG[k] + '/SHA256SUMS.txt'))}
GP8 = jl(gp(PKG['GP008'] + '/effects.json'))['effects']
EVMAP = {
 'id': 'ART-COMBAT-10 弹道表现事件映射（备用）',
 'rule': '只按两次呈现之间已提交的 pursuit.gun 计数增量出表现：Fired +1 → 炮口焰与一条外射曳光；Hits +1 → GP008 金属命中；Breaks +1 只表示敌艇规避。读档（rules 2 恢复）、暂停、拒写都设基线，不补播、不排队。不按播放时长推断结果，也不出现胜利表现。',
 'nativeRun': {'fired': NATIVE['fired'], 'hits': NATIVE['hits'], 'breaks': NATIVE['breaks'], 'ammo': NATIVE['ammo'], 'events': '3 × 炮口焰与曳光，1 × 敌艇规避（与第一发同一步），0 × 金属命中', 'receipts': RECEIPT},
 'stateDriven': '曳光本身已由 PresentFreightGun405 每帧按 gun.rounds 画出（演练替身），读档后只画仍在飞的弹丸，天然不重放；需要按增量触发的只有炮口焰（Fired +1）和命中（Hits +1）两个一次性表现。',
 'stateDrivenAt': [at('Private/WayfarerInterceptor317.inl', 'void AWayfarerGameRuntime::PresentFreightGun405(const WFFreightPursuit::FState& S){'), at('Private/WayfarerInterceptor317.inl', 'const double Length=FMath::Min(28.,V0.Size()*(3.1-Shot.Remaining));')],
 'baseIndex': pkgfile('COMBAT-01-P1', 'data/asset-reuse.json'),
 'events': [
  {'trigger': 'Fired +1', 'presentation': '奇偶交替的炮口出一次炮口焰，并出一条外射曳光（弹丸位置与速度在 gun.rounds 中）', 'socketRule': '出膛前按 Fired 的奇偶取炮管：射出后 Fired 为奇数（第 1、3 发）是 y = −0.095 m，即 UE muzzle_l；为偶数是 +0.095 m，即 muzzle_r（FireControl 的 Muzzle 计算）',
   'socketAt': at('Private/WayfarerPursuit.cpp', 'const FVector Muzzle=Pivot+Mount.RotateVector(FVector(1.8,G.Fired%2?.095:-.095,0.));'),
   'resources': [dict(pkgfile('GP008', 'textures/standard/T_GP008_muzzle.png'), id='GP008 muzzle', installed=None, pivot=GP8['muzzle']['pivotNormalized'], sizeCm=[GP8['muzzle']['nominalLengthCm'], GP8['muzzle']['nominalWidthCm']], fps=GP8['muzzle']['fps'], frames=GP8['muzzle']['frames'], axis='+U = +X along the barrel'),
                 dict(pkgfile('GP010-socket', 'fbx/SM_K01Def_barrels_LOD0.fbx'), id='GP010 muzzle_l / muzzle_r', installed='/Game/Turret251/Meshes/SM_K01Def_barrels', socketsUE={'muzzle_l': [180, -9.5, 0], 'muzzle_r': [180, 9.5, 0]}, axis='+X forward; native up −Z, roll not frozen'),
                 dict(pkgfile('GP008', 'textures/standard/T_GP008_tracer.png'), id='GP008 tracer', installed=None, pivot=GP8['tracer']['pivotNormalized'], sizeCm=[GP8['tracer']['nominalLengthCm'], GP8['tracer']['nominalWidthCm']], axis='head at +U')],
   'installedStandIn': '演练曳光替身：/Engine/BasicShapes/Sphere 加 /Game/Flight237/Materials/M_MK_Emissive，己方 Tint (1, .43, .08)；PresentFreightGun405 复用这条路径（首发实拍里可见）',
   'gaps': ['GP008 炮口焰、曳光都没建 Niagara 或材质，未安装', '曳光亮度候选仍需 GPU 对比（Deliveries251 GP008-runtime-candidate.json，Enabled=false）',
            'GP010 炮管原生朝上为 −Z、roll 未冻结：接入炮口焰前先核对 muzzle_l 在画面里仍在左侧，否则按奇偶取炮管会左右对调']},
  {'trigger': 'Hits +1', 'presentation': 'GP008 metal_hit：命中面外法线为 +X，单平面，不含伤口贴花', 'resources': [dict(pkgfile('GP008', 'textures/standard/T_GP008_metal_hit.png'), id='GP008 metal_hit', installed=None, pivot=GP8['metal_hit']['pivotNormalized'], sizeCm=[GP8['metal_hit']['nominalLengthCm'], GP8['metal_hit']['nominalWidthCm']], frames=GP8['metal_hit']['frames'], fps=GP8['metal_hit']['fps'])],
   'missingFields': {'hitPointCm': None, 'hitNormal': None},
   'gapsAt': at('Private/WayfarerPursuit.cpp', 'if(Wall||Hit||Shot.Remaining<=0)Gun.Rounds.RemoveAtSwap(I);'),
   'gaps': ['命中时弹丸直接移除，gun 记录里没有命中点和法线：要么由工程在命中那一步给出临时的命中点和法线，要么放在 GP007 中心（需决定）', 'metal_hit 未安装', '本次原生验证零命中，这一行只按契约映射，未见实拍', '契约规定命中没有玩法后果，所以不出现胜利、击毁或伤害表现']},
  {'trigger': 'Breaks +1', 'presentation': '只表示敌艇规避：状态行在许可撤销后为「敌艇规避」，GP007 按规避速度飞离，沿用现装尾焰；不是胜利，追逐仍只按进入接应区或截击艇放弃搜索结束',
   'resources': [dict(pkgfile('GP007-P2', 'fbx/SM_GP007_hull_LOD0.fbx'), id='GP007 hull (+11 parts)', installed='/Game/InterceptorP2/Assembly/SM_GP007_<部件>', slots='M_GP007_Exterior / Recess / Exhaust')],
   'breakAt': at('Private/WayfarerPursuit.cpp', 'G.BreakVelocity=Side*125.;G.BreakRemaining=12.;++G.Breaks;break;'), 'gaps': []},
  {'trigger': '读档 / 暂停 / 拒写', 'presentation': '无。读档恢复 rules 2 的 gun 记录后，以读到的计数为基线；在飞弹丸照常继续，不重放出膛；暂停时追逐冻结；拒写时没有提交，所以没有增量', 'gaps': []}],
 'audio': {'existing': 'AUDIO-01 的 threat_confirmed、incoming_attack、threat_cleared（未安装、未试听）', 'ownFire': None, 'ownHit': None, 'evasion': None, 'note': '没有己方开火、命中、敌艇规避的提示音；本轮不做'},
 'stopRule': '除命中点和法线（Hits）外没有新的事件图元缺口；按派单停止备用，提交主要任务。'}
# ---------------------------------------------------------------- bindings
BIND = {
 'id': 'ART-COMBAT-10 命令与字段绑定（MAIN405）', 'contract': {'path': SPEC['contract'], 'sha256': CONSHA}, 'contractReview': {'path': SPEC['contractReview'], 'sha256': sha(gp(SPEC['contractReview']))},
 'status': 'MAIN405 已安装（桌面与编辑器已发布，Shipping %s）。本样板按契约与现装源码绑定，不改任何数值。' % ORIG['executableSHA256'][:8],
 'nativeRun': {'shots': NATIVE['fired'], 'hits': NATIVE['hits'], 'breaks': NATIVE['breaks'], 'ammo': '18 → %d' % NATIVE['ammo'], 'end': RECEIPT['safe']['1080']['result'],
               'firstShotElapsedS': RECEIPT['firstShot']['1080']['elapsed'], 'safeElapsedS': RECEIPT['safe']['1080']['elapsed'], 'note': '第一发出膛的同一步敌艇已开始规避；不是击毁，也不是自动胜利'},
 'commands': [
  {'command': 'encounter:defend', 'entry': '状态框下方唯一的动作按钮「自卫点射」（主色），位于 (32, 282)', 'at': [at('Private/WayfarerWorkbench298.inl', 'BenchButton(Id,Armed?TEXT("停止点射"):TEXT("自卫点射")'), at('Private/WayfarerGameRuntime.cpp', 'if(Command==TEXT("encounter:defend")||Command==TEXT("encounter:cease")){')],
   'guards': '在座位或外视；escape 阶段；未暂停、无面板、无保存失败。RequestDefense 还要求：追逐中、余弹 > 0、距离 ≤ 3200 m；已经许可时直接返回，不延长这一轮。',
   'guardAt': [at('Private/WayfarerGameplayStellar.cpp', 'bool FWayfarerGameplay::RequestPursuitDefense(bool Enabled){'), at('Private/WayfarerFreightPursuit.cpp', 'if(G.Authorized)return true;'), at('Private/WayfarerFreightPursuit.cpp', 'if(G.Ammo<=0||WFPursuit::Separation(S0.Run)>3200.)return false;')],
   'effect': '先提交检查点，再 SetPursuitDefense：许可，burstEnd = min(18, fired + 3)', 'effectAt': at('Private/WayfarerFreightPursuit.cpp', 'S0.DefenseReady=true;G.Authorized=true;S0.BurstEnd=FMath::Min(18,G.Fired+3);'),
   'refusal': 'SetPursuitDefense 失败时 StellarFailure，什么都不提交。实拍可见顶部「保存失败 · 已停在最后确认位置」与「重试保存 C」；源码另设 Message「自卫指令未保存，按 C 重试后重新下令。」，画面上没有第二句同义原因（符合 MAIN404 决定）。C 重试保存并恢复航行，不会暗中补发；之后按钮回到「自卫点射」，玩家看得出需要重新下令。',
   'refusalAt': [at('Private/WayfarerGameplayStellar.cpp', 'Message=TEXT("自卫指令未保存，按 C 重试后重新下令。")'), at('Private/WayfarerDefense405Audit.inl', 'TEXT("retry cannot secretly execute refused defense")')],
   'refusalOriginal': BASES['refused']},
  {'command': 'encounter:cease', 'entry': '同一按钮，许可期间显示「停止点射」（首发实拍可见）', 'effect': '撤销许可，burstEnd = fired；在飞的弹丸继续飞', 'effectAt': at('Private/WayfarerFreightPursuit.cpp', 'G.Authorized=false;S0.BurstEnd=G.Fired;')},
  {'command': 'travel（C）', 'effect': '拒写后重试保存并恢复航行；追逐结束后「导航接管 C」恢复航线；其余情况仍是导航接管（不变）'},
  {'command': 'pause（Esc）', 'effect': '追逐冻结，追逐装饰隐藏，拒绝自卫命令；恢复后不补播', 'at': at('Private/WayfarerDefense405Audit.inl', 'TEXT("pause freezes defense and rejects commands")')}],
 'fields': [
  {'field': 'pursuit.rules', 'values': '1（无炮）/ 2（首次明确下令之后）', 'presentation': '不直接呈现；rules 为 2 时才恢复 gun 记录（24 个键）', 'at': at('Private/WayfarerFreightPursuit.cpp', 'if(Data->Values.Num()!=(Defense?24:23)')},
  {'field': 'pursuit.gun.authorized', 'presentation': '按钮文字（停止点射 / 自卫点射），以及状态等待射界 / 瞄准中 / 点射中'},
  {'field': 'pursuit.gun.arc / onAim', 'presentation': '状态等待射界 / 瞄准中 / 点射中'},
  {'field': 'pursuit.gun.ammo', 'presentation': '状态行末尾「N / 18」；为 0 时按钮置灰，原因就在状态行「弹药耗尽」'},
  {'field': 'pursuit.gun.fired / hits / breaks', 'presentation': '按已提交增量出弹道表现，见 event-map.json'},
  {'field': 'pursuit.gun.breakRemaining', 'presentation': '许可撤销后大于 0 时状态为「敌艇规避」（不是胜利）；许可期间仍显示「点射中」'},
  {'field': 'pursuit.gun.rounds', 'presentation': '在飞曳光逐帧按它画出；读档后照常继续，不重放炮口焰', 'at': at('Private/WayfarerInterceptor317.inl', 'void AWayfarerGameRuntime::PresentFreightGun405(const WFFreightPursuit::FState& S){')},
  {'field': 'pursuit.gun.burstEnd / yaw / pitch / cooldown / heat / breakVelocity', 'presentation': '不进状态行；炮塔姿态只驱动模型'},
  {'field': 'presentation.outcome（patrol / lost_contact / none）', 'presentation': '只有它结束追逐：阶段转为 await，追逐状态框与自卫按钮一起隐藏，出现「已脱离截击艇」与「导航接管 C」（安全结束实拍）；命中、规避都不改它',
   'at': [at('Private/WayfarerFreightPursuit.cpp', '{"outcome",Result==WFPursuit::EResult::Patrol?"patrol":Result==WFPursuit::EResult::LostContact?"lost_contact":"none"},'),
          at('Private/WayfarerPursuitHUD404.inl', 'if(!Active(G)||G.Blocked()||!G.Panel.IsEmpty()||G.Flight.SaveFailed'), at('Private/WayfarerWorkbench298.inl', 'Line(Body,TEXT("已脱离截击艇"),21);')]}],
 'statusLine': {'rule': SPEC['status']['rule'], 'format': SPEC['status']['format'], 'at': at('Private/WayfarerFreightPursuit.cpp', 'FString WFFreightPursuit::DefenseStatus(const FState& S0){'),
                'layout': '状态框第 4 行：(48, 236)，18 pt，sRGB (236, 229, 205)；框高 164', 'layoutAt': at('Private/WayfarerPursuitHUD404.inl', 'Text(FVector2f(48,236),V.Defense,18,FLinearColor(.84,.79,.61));')},
 'button': {'installed': SPEC['buttonRule']['enabledWorkTree'], 'proposed': SPEC['buttonRule']['enabledProposed'], 'at': at('Private/WayfarerWorkbench298.inl', '!PursuitHeld404&&!G.Blocked()&&P.Run.Gun.Ammo>0&&(G.Seated||G.External)')},
 'issues': [{'id': 'I-01', 'severity': '影响正常使用但不阻断主线：死按钮，违反《玩家界面文案必读》「动作受阻要在动作旁说明原因」', 'what': '目标超过 3200 m（第 1 行显示「目标位置不明」）时，自卫点射仍是可用的主色按钮；点下后 RequestPursuitDefense 在检查点之前就返回 false，不保存，也不提示。规避拉开距离后再想下第二轮时最容易遇到。',
             'fix': '按钮可用条件补上 (Authorized || Observed)，原因就在第 1 行「目标位置不明」；同时把 Observed 加进 ClientHUD 的界面重建键（现在只有 |gun:Authorized:Ammo==0），否则距离进出 3200 m 时按钮不刷新。也可以保留可点，在拒绝时给出原因。',
             'at': [at('Private/WayfarerFreightPursuit.cpp', 'if(G.Ammo<=0||WFPursuit::Separation(S0.Run)>3200.)return false;'),
                    at('Private/WayfarerGameplayStellar.cpp', '!(External||Seated)||WFSecurity::Phase(Session.Data())!=TEXT("escape")||!PursuitSample(R)||!WFFreightPursuit::RequestDefense(R,Enabled))return false;'),
                    at('Private/WayfarerWorkbench298.inl', '!PursuitHeld404&&!G.Blocked()&&P.Run.Gun.Ammo>0&&(G.Seated||G.External)'),
                    at('Private/WayfarerClientHUD.cpp', 'Key+=FString::Printf(TEXT("|gun:%d:%d"),P.Run.Gun.Authorized,P.Run.Gun.Ammo==0);'),
                    at('Private/WayfarerFreightPursuit.cpp', 'const bool Observed=!Hold&&S0.Run.Result==WFPursuit::EResult::Pursuing&&WFPursuit::Separation(S0.Run)<=3200.;')]}],
 'stillOpen': ['本船船体遮挡：沿用演练射界和场景 Cover；正式 Arena 不设 Cover', 'GP010 的最终射界和热区 D5 仍待工程，不算通过', 'GP008 炮口焰、曳光、命中均未安装；命中点和法线不在记录里（见 event-map）', '曳光已按 gun.rounds 逐帧呈现（替身）；炮口焰与命中两个一次性表现还没有按增量触发的生产者，也没有提示音'],
 'decisionsRecorded': ['MAIN404：保存失败时已有顶部原因加一个 C 重试，不再加第二句相同原因（MAIN405 拒写实拍符合）', 'MAIN404：仪表整条保护带保留', 'MAIN404：两行状态框、敌方标记与趋势分色、接应结果细分文案，列入下一次实际接入'],
 'installed': True, 'installedSource': {'plan': SPEC['installedPlan'], 'sha256': sha(gp(SPEC['installedPlan'])), 'shipping': ORIG['executableSHA256']}}
jd(BIND, os.path.join(WORK, 'data', 'bindings.json')); jd(EVMAP, os.path.join(WORK, 'data', 'event-map.json'))
jd({'id': 'source snapshot (listed separately)', 'contract': {'path': SPEC['contract'], 'sha256': CONSHA}, 'contractReview': BIND['contractReview'], 'originalsIndex': {'path': SPEC['originals'], 'sha256': ORIGSHA},
    'installedIdentity': {'path': SPEC['installedPlan'], 'sha256': sha(gp(SPEC['installedPlan'])), 'shipping': ORIG['executableSHA256']}, 'previousIdentity': SPEC['previousPlan'],
    'originals': BASES, 'receipts': RECEIPT, 'files': SNAPSHOT}, os.path.join(WORK, 'data', 'source-snapshot.json'))
COVER = {s['id']: s['view'] for s in FIX['states'] if s.get('measured')}
jd({'id': 'missing real images (states without a MAIN405 original)', 'covered': [{'state': k, 'original': SPEC['views'][v]['original'], 'tiers': BASES[v]} for k, v in COVER.items()],
    'missing': [
     {'what': '驾驶座或外视中的「等待射界」「瞄准中」与停止点射按钮', 'states': ['T1', 'T2', 'T8d']},
     {'what': '第 2、3 发（点射中 16 / 18）与炮口焰', 'states': ['T4', 'T3d', 'T4d', 'T5d']},
     {'what': '一轮打完后的「敌艇规避　15 / 18」与敌艇在画面中飞离', 'states': ['T5']},
     {'what': '规避结束后继续脱离（炮塔待命　15 / 18）', 'states': ['T8']},
     {'what': '命中（GP008 金属命中）', 'states': ['H1'], 'note': '原生验证零命中，示意分支'},
     {'what': '停火后弹丸仍在飞', 'states': ['T0c', 'T3c', 'T4c']},
     {'what': '弹药耗尽', 'states': ['E0']},
     {'what': '目标位置不明时的按钮状态（I-01）', 'states': ['U0']},
     {'what': '首发后读档，在飞曳光继续', 'states': ['L4'], 'note': '原生第二进程只核对 Fired 与在飞弹丸，没有拍图'},
     {'what': '下令前的炮塔待命', 'states': ['T0']}],
    'rule': '有实拍的状态（T3 首发、R0 拒写、T9 安全结束）直接显示原图，不改任何像素；其余状态只在中性底板上画第 4 行与一个动作，第 1–3 行无实测值留空'}, os.path.join(WORK, 'data', 'missing-images.json'))
jd({'units': SPEC['units'], 'tiers': SPEC['tiers'], 'box': SPEC['box'], 'delta': SPEC['delta'], 'illustration': SPEC['illustration'], 'hotspots': {k: v['hotspots'] for k, v in SPEC['views'].items() if k != 'source'},
    'measured': MEAS}, os.path.join(WORK, 'data', 'layout.json'))
open(os.path.join(WORK, 'data', 'snapshot-fixtures.json'), 'wb').write(open(os.path.join(SRC, 'cd10_fixtures.json'), 'rb').read())
html = open(os.path.join(SRC, 'cd10.template.html'), encoding='utf-8').read()
font = os.path.relpath(gp(SPEC['fonts']), WORK).replace('\\', '/') + '/'
for k, v in (('/*@FONT@*/', font), ('/*@SPEC@*/', json.dumps(SPEC, ensure_ascii=False)), ('/*@SNAP@*/', json.dumps(FIX, ensure_ascii=False)), ('/*@ASSETS@*/', json.dumps({'bases': BASES}, ensure_ascii=False))):
    assert k in html, k; html = html.replace(k, v)
os.makedirs(WORK, exist_ok=True); open(os.path.join(WORK, 'defense.html'), 'w', encoding='utf-8', newline='\n').write(html)
jd({'checks': CHECKS, 'passed': all(c['ok'] for c in CHECKS)}, os.path.join(WORK, 'data', 'build-checks.json'))
print('CD10_BUILD checks', len(CHECKS), 'failed', [(c['name'], str(c['detail'])[:200]) for c in CHECKS if not c['ok']], 'native', NATIVE, 'html', len(html))
sys.exit(0 if all(c['ok'] for c in CHECKS) else 1)
