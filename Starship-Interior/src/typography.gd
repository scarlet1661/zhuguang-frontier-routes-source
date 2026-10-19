extends RefCounted
## Bundled fonts: consistent in the portable build, with no OS font dependency.
static var files: Dictionary={}
static var styles: Dictionary={}

static func face(path: String) -> FontFile:
	if files.has(path): return files[path]
	var font:=FontFile.new()
	font.data=FileAccess.get_file_as_bytes("res://assets/fonts/"+path)
	font.allow_system_fallback=false
	font.antialiasing=TextServer.FONT_ANTIALIASING_GRAY
	font.hinting=TextServer.HINTING_LIGHT
	files[path]=font
	return font

static func ui(emphasis: bool=false) -> Font:
	if styles.has(emphasis): return styles[emphasis]
	var ts:=TextServerManager.get_primary_interface()
	var chinese:=FontVariation.new()
	chinese.base_font=face("NotoSansSC.ttf")
	chinese.variation_opentype={ts.name_to_tag("wght"):550 if emphasis else 430}
	var font:=FontVariation.new()
	font.base_font=face("BarlowSemiCondensed-SemiBold.ttf" if emphasis else "BarlowSemiCondensed-Regular.ttf")
	font.opentype_features={ts.name_to_tag("tnum"):1}
	font.fallbacks=[chinese]
	styles[emphasis]=font
	return font
