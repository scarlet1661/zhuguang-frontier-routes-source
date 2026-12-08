GLARE_SKIN='Binnacle | deep green-grey grained glare skin'


def native_specular(record):
    if record['source']!=GLARE_SKIN:
        return record['specular']
    # Blender Principled offsets the Fresnel reflectance of its own IOR with
    # 2 * Specular IOR Level. Unreal's dielectric Specular maps 0..1 to F0 0..0.08.
    ior=record['ior']
    return ((ior-1)/(ior+1))**2 * (2*record['specular']) / .08
