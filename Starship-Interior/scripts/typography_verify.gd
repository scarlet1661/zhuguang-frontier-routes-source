extends "res://scripts/dock_services_verify.gd"

func check_buttons(node: Node) -> void:
	if node is Button and node.is_visible_in_tree() and not node.text.is_empty():
		var font: Font=node.get_theme_font("font")
		var width:=0.0
		for line in node.text.split("\n"):
			width=maxf(width,font.get_string_size(line,HORIZONTAL_ALIGNMENT_LEFT,-1,node.get_theme_font_size("font_size")).x)
		check("button text fits: "+node.text,width<=node.size.x-12)
	for child in node.get_children(): check_buttons(child)

func run() -> void:
	var save_path:=""
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): save_path=arg.trim_prefix("--mission-save=")
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
	if save_path.is_empty() or output_dir.is_empty() or FileAccess.file_exists(save_path): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new(); viewport.size=Vector2i(1024,720)
	viewport.own_world_3d=true; viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_2X; root.add_child(viewport)
	await new_game()
	check("bundled Latin font active",game.hud.font.base_font.get_font_name().contains("Barlow"))
	check("bundled Chinese font active",game.hud.font.fallbacks[0].base_font.get_font_name().contains("Noto Sans SC"))
	check("Chinese body and headings use distinct weights",game.hud.font.fallbacks[0].variation_opentype!=game.hud.title_font.fallbacks[0].variation_opentype)
	check("ship signage uses same typography",game.ship.font==game.hud.title_font)
	var missing:=""
	var seen:={}
	for name in DirAccess.get_files_at("res://src"):
		if name.get_extension()!="gd": continue
		for character in FileAccess.get_file_as_string("res://src/"+name):
			var code:=character.unicode_at(0)
			if code<=32 or seen.has(code): continue
			seen[code]=true
			if not game.hud.font.has_char(code) or not game.hud.title_font.has_char(code): missing+=character
	check("all source UI glyphs covered by bundled fonts",missing.is_empty(),missing)
	var one: float=game.hud.title_font.get_string_size("1111",HORIZONTAL_ALIGNMENT_LEFT,-1,30).x
	var eight: float=game.hud.title_font.get_string_size("8888",HORIZONTAL_ALIGNMENT_LEFT,-1,30).x
	check("instrument numerals have stable widths",is_equal_approx(one,eight))
	key(KEY_ESCAPE); await frames()
	check("menu fits720p",Rect2(0,0,1024,720).encloses(game.hud.menu.get_global_rect()))
	check_buttons(game.hud.menu)
	await shot("01-font-menu-720")
	key(KEY_ESCAPE); key(KEY_V); await frames()
	check("free route panel fits720p",Rect2(0,0,1024,720).encloses(game.flight_ui.panel.get_global_rect()))
	check_buttons(game.flight_ui.panel)
	check("station drawer fits720p",Rect2(0,0,1024,720).encloses(game.flight_ui.drawer.get_global_rect()))
	check_buttons(game.flight_ui.drawer)
	await shot("02-font-flight-720")
	await services("task")
	check_buttons(game.mission_ui.panel)
	await shot("03-font-orders-720")
	click(game.mission_ui.tab_buttons.market); await frames()
	check_buttons(game.mission_ui.panel)
	for good in game.mission_ui.commerce.cells:
		for cell in game.mission_ui.commerce.cells[good]:
			check("market cell fits: "+cell.text,cell.get_theme_font("font").get_string_size(cell.text,HORIZONTAL_ALIGNMENT_LEFT,-1,cell.get_theme_font_size("font_size")).x<=cell.size.x)
	await shot("04-font-market-720")
	await close_station()
	key(KEY_V); await frames()
	if not await route([Vector3(0,0,0),game.ship.PILOT_ACCESS],"walk to font cockpit preview"): return finish()
	key(KEY_E); await frames()
	viewport.size=Vector2i(1920,1080); await frames(10)
	check("cockpit controls fit1080p",Rect2(0,0,1920,1080).encloses(game.flight_ui.panel.get_global_rect()))
	await shot("05-font-cockpit-1080")
	finish()
