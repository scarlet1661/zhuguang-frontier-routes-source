# ART-UI-19 navigation map staging-p0 (Claude, MAIN573): assembles the single-file navigation-map.html (template + nav.json + resolved fixture + nm_adapter.js)
# and writes field-mapping.json. Task names / target ports are resolved from the catalog rows in nav.json (never typed here). Usage: python nm_build.py <work dir>
import sys, os, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True
W = sys.argv[1]; NAV = json.load(open(os.path.join(W, 'nav.json'), encoding='utf-8')); FX = json.load(open(os.path.join(HERE, 'fixture.json'), encoding='utf-8'))
CON = {c['id']: c for c in NAV['contracts']}
for k, p in FX['presets'].items():
    tl = []
    for t in FX['taskSets'][p.pop('tasks')]:
        c = CON[t['id']]; tl.append({'id': c['id'], 'name': c['name'], 'stage': t['stage'], 'targetId': c[t['target']], 'targetRole': t['target']})
    p['taskLinks'] = tl
fixture = {'note': FX['note'], 'presets': FX['presets']}
json.dump(fixture, open(os.path.join(W, 'fixture.resolved.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
html = open(os.path.join(HERE, 'nm.template.html'), encoding='utf-8').read(); js = open(os.path.join(HERE, 'nm_adapter.js'), encoding='utf-8').read()
assert not re.search(r"//[^\n]*[一-鿿]", js), 'keep Chinese out of adapter comments (the vocabulary check reads quoted literals)'
html = html.replace('/*NAV*/', 'const NAV = ' + json.dumps(NAV, ensure_ascii=False) + ';').replace('/*FIXTURE*/', 'const FIXTURE = ' + json.dumps(fixture, ensure_ascii=False) + ';').replace('/*ADAPTER*/', js)
open(os.path.join(W, 'navigation-map.html'), 'w', encoding='utf-8', newline='\n').write(html)
FM = {'schema': 'nm-field-mapping/1', 'task': 'MAIN573 ART-UI-19', 'contract': NAV['contract'],
 'rule': 'installed = an existing source the adapter can read today; planned = an aggregation engineering must add (contract fields list); ui-local = presentation state with no save field. The sample fixture only stands in for these inputs.',
 'fields': [
  {'name': 'dockedId', 'status': 'installed', 'source': 'G.Flight.State.Dock', 'use': 'current-dock marker (filled square); empty = in flight -> map read-only'},
  {'name': 'committedDestinationId', 'status': 'installed', 'source': 'G.Flight.Destination', 'use': 'committed-destination marker (hollow diamond) and the thin current -> destination line'},
  {'name': 'previewDestinationId', 'status': 'ui-local', 'source': 'UI selection, initialised from the committed destination; Esc clears it', 'use': 'preview marker (ring with ticks) and the card; no save field'},
  {'name': 'selectedTaskId', 'status': 'ui-local', 'source': 'UI selection of a task row', 'use': 'row highlight; never SelectOrder / ChooseTransportRoute / accept'},
  {'name': 'nodes[].id/name/system/pos/kind', 'status': 'installed', 'source': 'WFCatalog::Places (name, surface flag -> 地表港 / 空间站) + WFStellar::Locations (system metres)', 'use': 'top-down per-system projection; clusters < 1e9 m get a local zoom inset'},
  {'name': 'preview.valid / reason / visible / interstellar / destinationType', 'status': 'installed', 'source': 'WFRoutePreview::ForSession(Session, previewDestinationId)', 'use': 'card line or the one reason beside the action'},
  {'name': 'preview.quantumSeconds', 'status': 'installed (per destination)', 'source': 'WFRoutePreview::ForSession -> Query: quantum segment only', 'use': 'card line {type} · 量子 {seconds} 秒 as the installed route row; null -> hidden. Never relabelled as the whole voyage.'},
  {'name': 'preview.durationSeconds', 'status': 'installed when visible', 'source': 'WFRoutePreview::ForSession interstellar branch', 'use': 'card line 跨星系跃迁 · 约 {n}秒 (installed Summary); null -> hidden'},
  {'name': 'canConfirm / confirmReason', 'status': 'planned', 'source': 'read-only admission matching Gameplay.ChooseDestination + Session.ChooseDestination; runtime rechecks on click', 'use': '设为目的地 enabled / its one reason'},
  {'name': 'feedback', 'status': 'installed result (MAIN575 controller field)', 'source': 'the confirm result text, e.g. Session.Commit failure 保存失败，本次操作未生效。 (WayfarerSession.cpp:80) returned by ChooseDestination; read directly, never parsed from generic notices', 'use': 'non-empty -> the one reason beside the same 设为目的地 button; committed destination and the map stay old'},
  {'name': 'canDepart / departureReason', 'status': 'planned', 'source': 'existing CanTravel, Aboard, ReadOnly, Cargo.Busy and DepartureCause / DepartureHint', 'use': '启航 · C enabled / its one reason; no new departure rule'},
  {'name': 'taskLinks[].id/name/stage/targetId', 'status': 'planned', 'source': 'per contract stage: remote not accepted -> C.FixedOrigin; local not accepted -> existing order page; loaded -> accepted destination; settled -> none (WFTransport::Choice / OrderOffer / FixedOrigin / FixedDestination)', 'use': 'task rows; remote -> locate pickup port; local / accepted (MAIN575: accepted but not loaded) -> 看委托   F2; loaded -> locate delivery port'},
  {'name': 'routePoints / shipPosition', 'status': 'not supplied (P0)', 'source': '-', 'use': 'hidden: no planner, no in-transit ship mark; only the thin two-end line current -> committed'}],
 'nativeSnapshots': 'MAIN575 Tools/Navigation575 controller frames (ART-UI-19-navigation-map-main575-engineering.json) carry these same names: dockedId ("" in flight), committedDestinationId, previewDestinationId, preview{valid, destinationType, quantumSeconds ...}, canConfirm / confirmReason, feedback, canDepart / departureReason, taskLinks[]{id, name, targetId, stage, nextAction}; nm_shots.js feeds all eight to adapt() as a cross-check',
 'commands': {'map marker / task row click': 'UI-local preview only', 'Esc': 'cancel the unconfirmed preview; committed destination unchanged', '设为目的地': 'port:<id> -> G.ChooseDestination (one existing commit)', '启航 · C': 'travel (existing C, unchanged guards)', '看委托   F2': 'open the existing Orders299 detail on the F2 bench'},
 'vocabulary': NAV['vocabulary']}
json.dump(FM, open(os.path.join(W, 'field-mapping.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('BUILT', os.path.getsize(os.path.join(W, 'navigation-map.html')), 'bytes;', len(FX['presets']), 'presets')
