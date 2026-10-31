# ART-WORLD-02 P1 (Claude): material slots used by the meadow / relay modules. Reused parameter materials keep their approved names and
# values (path + SHA of the manifest that defines them); the four additions fill gaps the 006 family has no slot for (photovoltaic cell,
# solar mirror, non-emissive signal red) and the two beacon colours come from the FLIGHT-01 marker family. Only MI_AGP006_HullPanel gets
# the shared W02 detail maps (optional binding, averages unchanged). Emission strength values are preview-only; engineering owns them.
GA = 'Starship-Interior/artifacts/gameplay-art/'
SRC = {'006A': (GA + 'ART-GP-006-main173-closeout/staging/ART-GP-006A-haven-r4/manifest.json', 'c84f05eba8d9c783e2cdbb0f3c6633e9d99cc01acebe91a9837c2f885d210312'),
       '006C': (GA + 'ART-GP-006C-qinghe/staging-near/manifest.json', '6b3bb16ab0f0aba4c08185c27b49a94bfccee255ed3961e3a2752f77ffde70d3'),
       'FLIGHT01': (GA + 'ART-FLIGHT-01-flight-visuals-v1/staging-p1/markers.json', None),
       'r4': ('Starship-Interior/artifacts/stellar-concepts-main165-r4/source/build_stations.py', None)}
MATERIALS = {
    'MI_AGP006_HullPanel': dict(base=(0.5, 0.51, 0.49), rough=0.55, metal=0.0, source='006A', textures='T_W02_HullPanel_*'),
    'MI_AGP006_StructureDark': dict(base=(0.06, 0.065, 0.07), rough=0.6, metal=0.3, source='006A'),
    'MI_AGP006_HazardAmber': dict(base=(0.8, 0.42, 0.1), rough=0.45, metal=0.0, source='006A'),
    'MI_AGP006_PaintGreen': dict(base=(0.16, 0.34, 0.12), rough=0.5, metal=0.0, source='006A'),
    'MI_AGP006_RustPaint': dict(base=(0.36, 0.2, 0.1), rough=0.65, metal=0.0, source='006A'),
    'MI_AGP006_WindowWarm': dict(base=(0.2, 0.18, 0.15), rough=0.4, metal=0.0, emit=(1.0, 0.72, 0.42), preview=7.0, source='006A'),
    'MI_AGP006_Beacon': dict(base=(0.3, 0.02, 0.02), rough=0.4, metal=0.0, emit=(1.0, 0.08, 0.04), preview=40.0, source='006A'),
    'MI_AGP006_GreenhouseGlass': dict(base=(0.1, 0.14, 0.12), rough=0.12, metal=0.0, source='006C', note='glazing: translucent / reflective in engine; preview opaque'),
    'MI_AGP006_TurbineWhite': dict(base=(0.82, 0.83, 0.82), rough=0.45, metal=0.0, source='006C'),
    'MI_W02_SolarCell': dict(base=(0.015, 0.025, 0.07), rough=0.22, metal=0.3, source='r4', gap='photovoltaic cells (SolarWing): no 006 slot'),
    'MI_W02_Mirror': dict(base=(0.92, 0.92, 0.9), rough=0.04, metal=1.0, source='r4', gap='greenhouse solar mirrors: no 006 reflector slot'),
    'MI_W02_SignalRed': dict(base=(0.62, 0.07, 0.05), rough=0.5, metal=0.0, source='r4', gap='relay identification bands / supply tank: 006 red slots are emissive'),
    'MI_MK_Emissive_PortAmber': dict(base=(0.25, 0.155, 0.045), rough=0.4, metal=0.0, emit=(1.0, 0.62, 0.18), preview=20.0, source='FLIGHT01',
                                     parent='M_MK_Emissive', note='portSideLinear (left, amber); flashing / intensity engine-owned'),
    'MI_MK_Emissive_StarboardTeal': dict(base=(0.0625, 0.2125, 0.2), rough=0.4, metal=0.0, emit=(0.25, 0.85, 0.80), preview=20.0, source='FLIGHT01',
                                         parent='M_MK_Emissive', note='starboardSideLinear (right, teal); flashing / intensity engine-owned'),
}
