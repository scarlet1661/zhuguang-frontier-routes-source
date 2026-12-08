# ART-GP-007 (Claude, concept): gp007-spec.json - what the boards propose, in one file for Codex (no numbers for range, hit points,
# damage or rate of fire anywhere). Reads the per-board JSON in <out dir>. Usage: python gp007_spec.py <k01_tris.npz> <k01.json> <out dir>
import sys, os, json, hashlib
NPZ, JS, OUT = sys.argv[1:4]
L = lambda n: json.load(open(os.path.join(OUT, n), encoding="utf-8"))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
SIL, LAD, OCC, ICO = L("silhouette.json"), L("id-ladder.json"), L("turret-occlusion.json"), L(os.path.join("icons", "icons.json"))
SPEC = {
 "status": "concept for Codex - stage 4 is not implemented; no mesh, collision, socket, LOD, material, VFX or runtime change; no range / hit points / damage / rate-of-fire numbers",
 "interceptor": {
  "workingName": "对手截击艇（暂名）", "class": "艇级与轻型之间的一类截击者（总体策划 6.1 / 6.7；飞船分级提案 §5 建议 15–20 m）",
  "sizeM": SIL["interceptorSizeM"], "boundsM": SIL["interceptorBoundsM"], "sizeStatus": "assumption (17 m class in 总体策划 6.1) - Codex's sample decides; K-01 is not scaled",
  "languageCandidate": "旧式可靠（改装）：暖灰厚板、外露管线、褪色识别色；阵营 / 标识留作运行时贴花面板", "interior": "none (exterior only)",
  "silhouette": {"top": "trident - spear-shaped fuselage + two outrigger drive pods", "frontRear": "H + dorsal fin", "side": "low spear + swept dorsal fin + chin gun bay",
                 "vsK01": "K-01 is a compact wedge with twin aft drives; no orthographic outline coincides"},
  "components": {"propulsion": {"parts": ["pod_S", "pod_P", "main_drive"], "feature": "双外挂推进舱 + 中央主推进"},
                 "sensor": {"parts": ["sensor_fin"], "feature": "背部后掠传感器鳍"}, "power": {"parts": ["reactor_hump"], "feature": "背部反应堆隆起"},
                 "cooling": {"parts": ["radiators"], "feature": "塔架散热板 ×4"}, "weapon": {"parts": ["gun_bay", "gun_barrels", "bay_doors"], "feature": "机腹双管炮舱（唯一武器）"}},
  "weapon": {"kind": "chin twin-gun bay - the only weapon", "bayYM": [2.6, 7.6], "muzzleYM": 7.6, "visualStates": ["stowed (flush bay)", "deployed (barrels out, doors hinged down)"],
             "arc": "fixed-forward or limited traverse is Codex's decision", "noNumbers": True},
  "exteriorStates": {"intact": "barrels out when deployed; three nozzles whole",
                     "damaged": "example port pod hit - intake cap missing (shape), local scorch on pod / nozzle / reactor hump; runtime: propulsion degraded",
                     "disabled": "dorsal fin snapped (shape), barrels retracted, wide scorch; drifting with drives off (runtime)",
                     "rule": "shape change first, darkening second; no explosion pack, no fire VFX in this pack"}},
 "identification": {"exampleCamera": LAD["exampleCamera"], "distanceForPixelSizeM": LAD["distanceM"],
                    "readability": {"128": "parts readable", "64": "trident / H and fin clear; barrels barely", "32": "pod pair + long nose proportion only",
                                    "16": "three dots or a short line - hand over to the HUD marker", "8": "a point - marker shape only"},
                    "basis": "CPU downsample judgement; in-engine AA / bloom / star field readability not verified"},
 "targetMarkers": [{"key": r["key"], "meaning": r["meaning"], "semantic": r["semantic"]} for r in ICO if r["key"].startswith("tgt_")],
 "markerRules": {"affiliation": "dashed square = unknown, square = identified not hostile, diamond = hostile", "hostileSubStates": "one added mark: spikes = weapons out, gap + leaving chevron = retreating, X = disabled",
                 "flash": "never flashing; a state change is one ~0.3 s outline-weight transition", "text": "name, distance and threat text are runtime text", "keys": "proposals - no runtime keys yet"},
 "componentDamage": {"components": ["propulsion", "sensor", "power", "cooling", "weapon"], "states": {"normal": "no mark", "degraded": "underline", "failed": "slash", "isolated": "brackets"},
                     "cabinLights": {"normal": "off", "degraded": "amber steady", "failed": "red slow pulse 1 Hz (<= 3 Hz)", "isolated": "white steady + isolation tag"},
                     "repair": "runtime diagnosis / material / progress; back to normal only after the test passes (总体策划 7.3)",
                     "hitFeedback": "single short highlight <= 0.15 s; repeated hits merged, at most 3 flashes per second per target; no exposure change, never over the HUD",
                     "icons": [r["key"] for r in ICO if r["key"].startswith("dmg_")]},
 "k01Turret": {"assumption": OCC["assumption"], "method": OCC["method"], "detail": "turret-occlusion.json",
               "candidates": {k: {kk: v[kk] for kk in ("yM", "baseTopZM", "baseUnevenM", "pivotZM", "maxMaskDeg")} for k, v in OCC["candidates"].items()},
               "notes": ["T1 forward of the starboard door, flat base", "T2 aft of the door, clear of TRANSIT-01 JC-A, but on the rising dorsal slope (~0.3 m under the ring)",
                         "hull masking below the horizon only at both; interior ceiling impact and the stow depth are not checked"]},
 "needsFromCodex": ["尺寸小样（长度 / 包络）", "射界：固定前射或可动角度", "对手武器挂点与炮口位置", "目标碰撞", "受损状态数与组件映射", "特效预算（命中、炮口、尾焰、受损）",
                    "K-01 炮塔位置、收放深度、供电、门梯净空", "运行时状态键：目标标记、组件状态"],
 "sources": {"k01Npz": {"file": "ART-FUT-TRANSIT-01-concept/work/k01_tris.npz", "sha256": sha(NPZ)}, "k01Json": {"file": "ART-FUT-TRANSIT-01-concept/work/k01.json", "sha256": sha(JS)},
             "k01Blend": "Starship-Unity-Lab/ArtSource/Exterior/KestrelExterior.blend (read-only via ART-FUT-TRANSIT-01 source/dump_k01.py)"}}
json.dump(SPEC, open(os.path.join(OUT, "gp007-spec.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("SPEC_OK", len(SPEC["targetMarkers"]), len(SPEC["componentDamage"]["icons"]))
