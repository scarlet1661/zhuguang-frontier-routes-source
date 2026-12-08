extends RefCounted
## Original, pre-baked optical maps: one pane, no stacked alpha films or refraction.
## Generate deliberately with artifacts/canopy-finish-v44/bake_glass.gd, never on entry.
static var cache: Dictionary = {}

static func material(dim: Vector2) -> StandardMaterial3D:
	var key:="%d_%d" % [roundi(dim.x*1000),roundi(dim.y*1000)]
	if cache.has(key):return cache[key]
	var maps: Dictionary={}
	for kind in ["albedo","roughness"]:
		var path: String="res://assets/canopy/"+key+"_"+kind+".png"
		var image:=Image.new()
		if image.load_png_from_buffer(FileAccess.get_file_as_bytes(path))!=OK:
			push_error("Missing pre-baked canopy map: "+path)
			return null
		image.generate_mipmaps()
		maps[kind]=ImageTexture.create_from_image(image)
	var m:=StandardMaterial3D.new()
	m.albedo_color=Color.WHITE;m.albedo_texture=maps.albedo
	m.metallic=0.0;m.metallic_specular=.50
	m.roughness=1.0;m.roughness_texture=maps.roughness
	m.roughness_texture_channel=BaseMaterial3D.TEXTURE_CHANNEL_RED
	m.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode=BaseMaterial3D.CULL_DISABLED
	m.texture_filter=BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	m.set_meta("canopy_finish",true);m.set_meta("pane_metres",dim)
	cache[key]=m
	return m
