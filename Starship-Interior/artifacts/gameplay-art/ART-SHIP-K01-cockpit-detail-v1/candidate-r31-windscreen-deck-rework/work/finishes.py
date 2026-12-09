import bpy, sys, json
sys.dont_write_bytecode = True
from pathlib import Path
out = Path(sys.argv[sys.argv.index('--') + 1]); lab = Path(sys.argv[sys.argv.index('--') + 2])
allowed = set(json.loads((lab / 'Automation/Evidence/K01HelmIntegration/native-r25/materials-source.json').read_text(encoding='utf8')))
rows = {}
for m in bpy.data.materials:
    if m.name not in allowed or not m.use_nodes: continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: rows[m.name] = None; continue
    def val(k):
        s = b.inputs.get(k)
        if s is None: return None
        v = s.default_value
        try: v = [round(x, 3) for x in v][:3]
        except TypeError: v = round(v, 3)
        return dict(v=v, linked=bool(s.is_linked))
    c = val('Base Color'); lum = round(0.2126 * c['v'][0] + 0.7152 * c['v'][1] + 0.0722 * c['v'][2], 3)
    rows[m.name] = dict(color=c, lum=lum, metallic=val('Metallic'), rough=val('Roughness'), emis=val('Emission Strength'), ecol=val('Emission Color'), alpha=val('Alpha'), trans=val('Transmission Weight'), users=m.users)
(out / 'finishes.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf8')
print('FINISHES', len(rows))
for n in ('R23 instrument | flight forged pull with keyed overmould', 'R25 | sill tread wear strip', 'Upholstery | waterfall seat and formed thigh rolls', 'R29 | starboard sill stowage | route notebook', 'R24 Deck | entry rolled tray', 'Hull lining | CockpitMesh_0756', 'Canopy return | continuous crown pressing', 'R24 windscreen | crown rail 2'):
    o = bpy.data.objects.get(n); print('OBJ', n, [s.name for s in o.data.materials] if o else None)
for o in bpy.data.objects:
    if o.type == 'MESH' and ('headrest' in o.name.lower() or 'Upholstery |' in o.name): print('UPH', o.name, [s.name for s in o.data.materials])