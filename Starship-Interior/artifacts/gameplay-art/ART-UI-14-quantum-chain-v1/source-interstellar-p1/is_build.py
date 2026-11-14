# ART-UI-14 work-interstellar-p1 (Claude, MAIN497 backup; copied from p0): build the clickable sample (adapter + fixture inlined) and the field table with soft
# source anchors (string found in the current file, line, file SHA - working source may move; nothing asserts whole-file hashes).
# Usage: python is_build.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]; GAME = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
PRIV = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
os.makedirs(W, exist_ok=True)
html = open(os.path.join(HERE, 'interstellar.template.html'), encoding='utf-8').read().replace('/*ADAPTER*/', open(os.path.join(HERE, 'adapter.js'), encoding='utf-8').read()).replace('/*FIXTURE*/', open(os.path.join(HERE, 'fixture.json'), encoding='utf-8').read())
open(os.path.join(W, 'interstellar-sample.html'), 'w', encoding='utf-8', newline='\n').write(html)
def anchor(fn, needle):
    p = os.path.join(PRIV, fn) if not fn.endswith('.h') else next(os.path.join(r, f) for r, _, fs in os.walk(os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source')) for f in fs if f == fn)
    for i, line in enumerate(open(p, encoding='utf-8'), 1):
        if needle in line: return {'file': os.path.relpath(p, LAB).replace('\\', '/'), 'line': i, 'found': True, 'needle': needle, 'fileSha256': sha(p)}
    return {'file': fn, 'found': False, 'needle': needle}
F = [
 ('snapshot.ModeId / Mode', 'WayfarerInterface225.cpp', 'R.ModeId=Phase==WFInterstellar::EPhase::Aligning', 'interstellar_align / _crossing / _exit, paused when !Auto; words 跃迁准备 / 跨星系跃迁 / 跃迁退出 / 暂停', 'align, crossing, paused', 'shown as given'),
 ('snapshot.Eta', 'WayfarerInterface225.cpp', 'if(R.DynamicVisible)R.Eta=FMath::CeilToDouble(FMath::Max(0.,IP.Duration()-IS.Elapsed));', 'real remaining seconds of the corridor, only while DynamicVisible', 'align, crossing', 'hidden (—) when absent or < 0'),
 ('snapshot.DynamicVisible / Auto', 'WayfarerInterface225.cpp', 'R.Auto=!IS.Paused&&!G.TransitPresentation().Suspended;', 'pause / suspension removes the clock', 'paused', 'clock hidden'),
 ('snapshot.Progress', 'WayfarerInterface225.cpp', 'R.Progress=FMath::Clamp(IS.Elapsed/IP.Duration(),0.,1.);', 'elapsed / duration', 'align, crossing', 'bar drawn only with a live Eta'),
 ('readout rule', 'WayfarerFlightGuidance.cpp', 'FString Readout(const WFUI225::FSnapshot& S)', 'installed: — / 约 N 秒 / N m/s; interstellar never reaches m/s while Eta >= 0', 'all flight', 'same rule; interstellar without Eta -> —'),
 ('instrument labels', 'WayfarerInstrument225.h', 'Text(246,87,TEXT("航速")', 'installed label 航速 sits over the time value in quantum / interstellar', 'align, crossing', 'proposal P1: 剩余 when Eta >= 0'),
 ('instrument distance', 'WayfarerInstrument225.h', 'Text(465,139,S.DynamicVisible?WFUI225::Metres(S.Guide.Distance)', 'Guide is never set in an interstellar transfer, so the installed column would read 0 m', 'align, crossing', 'proposal P2: — in interstellar modes'),
 ('route preview (interstellar row)', 'WayfarerRoutePreview.cpp', 'Map WFRoutePreview::ForSession', 'visible / valid / reason / durationSeconds from the corridor plan and the guards', 'no_core, ready, industrial_return', 'invisible rows are not drawn'),
 ('route reasons', 'WayfarerRoutePreview.cpp', 'Why=TEXT("需安装跃迁核心。")', '需先恢复寂静中继站。 / 需安装跃迁核心。 / 只读存档无法启航。 / 请先完成当前委托。', 'no_core', 'shown as given'),
 ('route summary / detail', 'WayfarerRoutePreview.cpp', 'return TEXT("跨星系跃迁 · 约 ")', '跨星系跃迁 · 约 N秒 / 准备、跃迁及退出约 N秒，离港与停靠另计。', 'ready, industrial_return', 'literal + the plan duration returned by the game'),
 ('corridor endpoints', 'WayfarerInterstellar.cpp', 'FEndpoint Home{TEXT("home"), TEXT("silent_relay")', 'home endpoint = 寂静中继站, neighbour = 工业港; CorridorPlan needs the origin port to be the endpoint', 'industrial_return', '启明港 row invisible from the industrial port'),
 ('plan duration', 'WayfarerInterstellar.h', 'double AlignSeconds = 6, CrossSeconds = 18, ExitSeconds = 4;', '28 s total; fixture input only', 'fixture', 'not used by the adapter'),
 ('cancel guard (X)', 'WayfarerInterstellar.cpp', 'return Valid(P, S) && !S.Paused && Phase(P, S) == EPhase::Aligning;', 'X cancels only while aligning and not paused', 'align, crossing', 'now read through FSnapshot.CanCancelInterstellar'),
 ('FSnapshot.Interstellar / CanCancelInterstellar / InterstellarResumeRequired', 'WayfarerInterface225.h', 'bool Interstellar=false,CanCancelInterstellar=false,InterstellarResumeRequired=false;', 'explicit cross-system booleans added by engineering (MAIN497)', 'all cross-system', 'missing -> X / C hidden, distance —, listed in gaps'),
 ('snapshot assignment', 'WayfarerInterface225.cpp', 'R.CanCancelInterstellar=R.DynamicVisible&&WFInterstellar::CanCancel(IP,IS);', 'cancellable only while live and aligning', 'align', 'X 取消跃迁 only when true'),
 ('HUD X caption', 'WayfarerClientHUD.cpp', 'TEXT(\"取消跃迁\")', 'installed BrakeCaption: 取消跃迁 in a transfer, 制动 otherwise', 'align, quantum_same', 'same captions'),
 ('resume caption', 'WayfarerGameplayStellar.cpp', 'TEXT(\"跃迁暂停 · C 继续\")', 'travel caption while resume is required', 'reentry', 'shown as given'),
 ('game messages', 'WayfarerGameplayInterstellar.cpp', 'Message=TEXT("按 C 继续跃迁。")', '按 C 继续跃迁。 / 跃迁中，无法中止。 / 跃迁已取消，按 C 返回入口港。 / 进入目的地进近', 'paused, crossing', 'shown only when the game sets them'),
 ('resume after re-entry', 'WayfarerInterface225.cpp', 'R.InterstellarResumeRequired=G.NeedsInterstellarResume();', 'gameplay flag now copied into FSnapshot', 'reentry', 'C 继续 only when true; the message line is not read'),
 ('jump core product', 'WayfarerManufacturing446.inl', 'Line(Detail,TEXT("解锁跨星系航道"),22);', 'factory detail of the jump core; ownership gates the corridor', 'no_core', 'not redrawn (MAIN493 preview separate)'),
 ('workbench pages', 'WayfarerWorkbench298.inl', 'Line(Mid,TEXT("寂静中继站"),30);', 'existing relay page; no interstellar strings in the workbench', '—', 'unchanged'),
]
rows = [{'field': f, 'anchor': anchor(fn, nd), 'meaning': m, 'states': st, 'whenMissing': wm} for f, fn, nd, m, st, wm in F]
GAPS = [{'id': 'G1', 'status': 'closed', 'what': 'cancel flag', 'now': 'FSnapshot.CanCancelInterstellar read directly'}, {'id': 'G2', 'status': 'closed', 'what': 'resume-required flag', 'now': 'FSnapshot.InterstellarResumeRequired read directly'},
        {'id': 'P1', 'status': 'partly done', 'what': 'base instrument layout still labels the time column 航速 (line 73); the transit layout uses 剩余 for S.Interstellar', 'ask': 'text-only switch on the base layout'},
        {'id': 'P2', 'status': 'open', 'what': 'instrument 距港 reads Guide.Distance (unset in a cross-system transfer)', 'ask': 'show — when S.Interstellar'}]
json.dump({'schema': 'ui14-interstellar-fields/2', 'sourceRoot': 'Starship-Unreal-Lab', 'fields': rows, 'gaps': GAPS, 'notFound': [r['field'] for r in rows if not r['anchor']['found']]}, open(os.path.join(W, 'fields.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('IS_BUILD html', len(html), 'fields', len(rows), 'not found', [r['field'] for r in rows if not r['anchor']['found']])
