# ART-WORLD-04 candidate-material-p1 (Claude, MAIN429): the binding plan as data, shared by the Blender step, the check and the package step. No geometry.
# Six private instances over two texture sets. A slot name is bound per PIECE (the frozen slot names repeat across the sites); slot names and order stay.
GA = 'Starship-Interior/artifacts/gameplay-art/'
W04 = GA + 'ART-WORLD-04-outer-belt-v1/staging-p0'
WIN = GA + 'ART-WORLD-05-station-interior-v1/candidate-window-p1'
STR, DRK, GLS, RCK, PNL = 'MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_W04_GreyGlass', 'MI_W04_GreyRock', 'MI_W04_GreyPanel'
IND = {'bc': 'textures/T_W04_Industrial_BC.png', 'n': 'textures/T_W04_Industrial_N.png', 'orm': 'textures/T_W04_Industrial_ORM.png', 'metresPerUvUnit': 4}
ROCK = {'bc': 'textures/T_W04_Rock_BC.png', 'n': 'textures/T_W04_Rock_N.png', 'orm': 'textures/T_W04_Rock_ORM.png', 'metresPerUvUnit': 32}
INSTANCES = {                                                                 # tint multiplies the BaseColor map (sRGB values); roughness scales ORM.G; metallic replaces ORM.B
    'MI_W04P1_HubPaint':   {'set': 'industrial', 'tintSrgb': [0.86, 0.90, 0.93], 'roughnessScale': 0.90, 'metallic': 0.0, 'normalStrength': 1.0, 'reads': 'kept-up cool white paint: the supply station'},
    'MI_W04P1_MineSteel':  {'set': 'industrial', 'tintSrgb': [0.80, 0.56, 0.20], 'roughnessScale': 1.15, 'metallic': 0.0, 'normalStrength': 1.0, 'reads': 'ochre machine paint: the mining plant'},
    'MI_W04P1_RelayFaded': {'set': 'industrial', 'tintSrgb': [0.60, 0.58, 0.53], 'roughnessScale': 1.45, 'metallic': 0.0, 'normalStrength': 1.6, 'reads': 'bleached, chalky old paint: the derelict relay'},
    'MI_W04P1_Frame':      {'set': 'industrial', 'tintSrgb': [0.20, 0.22, 0.25], 'roughnessScale': 1.00, 'metallic': 0.5, 'normalStrength': 1.0, 'reads': 'dark frames, trims, legs and the apron decks on all three sites'},
    'MI_W04P1_DarkPanel':  {'set': 'industrial', 'tintSrgb': [0.10, 0.17, 0.27], 'roughnessScale': 0.45, 'metallic': 0.2, 'normalStrength': 0.4, 'reads': 'smooth dark blue: window bands and lamp faces on the station, array panels and the core on the relay'},
    'MI_W04P1_MineRock':   {'set': 'rock', 'tintSrgb': [0.80, 0.70, 0.60], 'roughnessScale': 1.00, 'metallic': 0.0, 'normalStrength': 1.0, 'reads': 'matt brown-grey rock: not metal'}}
SITE_PAINT = {'outer_hub': 'MI_W04P1_HubPaint', 'belt_mine': 'MI_W04P1_MineSteel', 'silent_relay': 'MI_W04P1_RelayFaded'}
EXCLUDED = ['SM_W04_ApproachBuoy']                                              # contract: beacon buoy stays as it is
UV_RESCALE = {'SM_W04_Mine_RockMain': 8.0, 'SM_W04_Mine_RockB': 8.0, 'SM_W04_Mine_RockC': 8.0, 'SM_W04_Mine_Boulder': 8.0}   # UV0 divided by 8: 4 m -> 32 m per UV unit


def bind(piece, slot, site):
    """instance for one slot of one piece"""
    if slot == RCK: return 'MI_W04P1_MineRock'
    if slot in (GLS, PNL): return 'MI_W04P1_DarkPanel'
    if slot == DRK: return 'MI_W04P1_Frame'
    if 'Deck' in piece: return 'MI_W04P1_Frame'                                 # apron decks read as ground, the buildings on them carry the site colour
    return SITE_PAINT[site]

# Compatibility suggestion for the reused WORLD-02 units (not part of the candidate: no file of theirs changes). Their UV0 is the same 4 m box projection,
# so the industrial set fits as it is. Engineering may bind these two slots per site; every other slot of a unit keeps its installed material.
REUSE_SUGGESTION = {'MI_AGP006_HullPanel': 'sitePaint', 'MI_AGP006_StructureDark': 'MI_W04P1_Frame'}
