extends SceneTree

var viewport: SubViewport
var game: Node3D
var results: Array = []
var output_dir := ""

func _initialize() -> void:
	root.unfocusable = true
	root.position = Vector2i(-16000,-16000)
	root.hide()
	call_deferred("run")

func check(title: String, ok: bool) -> void:
	results.append({"check":title,"passed":ok})
	print(("PASS " if ok else "FAIL ")+title)

func frames(count: int = 6) -> void:
	for i in count: await process_frame

func key(code: int) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = true
	viewport.push_input(e)
	e = e.duplicate()
	e.pressed = false
	viewport.push_input(e)

func click_at(pos: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = pos
	motion.global_position = pos
	viewport.push_input(motion)
	for down in [true,false]:
		var e := InputEventMouseButton.new()
		e.position = pos
		e.global_position = pos
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = down
		viewport.push_input(e)

func screenshot(name_text: String) -> void:
	await RenderingServer.frame_post_draw
	viewport.get_texture().get_image().save_png(output_dir+"/"+name_text+".png")

func run() -> void:
	output_dir = ProjectSettings.globalize_path("res://artifacts/build-render")
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-output="): output_dir = arg.trim_prefix("--capture-output=")
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	viewport = SubViewport.new()
	viewport.size = Vector2i(1440,900)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	game = load("res://src/main.tscn").instantiate()
	viewport.add_child(game)
	game.auto_mode = true
	await frames(12)
	check("launch shows menu without mouse capture",game.hud.menu.visible and Input.mouse_mode==Input.MOUSE_MODE_VISIBLE)
	await screenshot("00-start-actual")
	click_at(game.hud.start_button.get_global_rect().get_center())
	await frames()
	check("click Start through viewport GUI",not game.hud.menu.visible and game.player.active)
	key(KEY_M)
	await frames()
	check("M opens map through input dispatch",game.hud.map_open and not game.player.active)
	await screenshot("09-map-actual")
	key(KEY_M)
	await frames()
	check("M closes map through input dispatch",not game.hud.map_open and game.player.active)
	key(KEY_F)
	await frames()
	check("F toggles flashlight",game.player.lamp.visible)
	key(KEY_F)
	key(KEY_ESCAPE)
	await frames()
	check("Esc pauses through input dispatch",game.hud.menu.visible and not game.player.active)
	check("pause uses Continue label",game.hud.start_button.text.contains("继续"))
	viewport.size = Vector2i(1280,800)
	await frames()
	var rect: Rect2 = game.hud.menu.get_global_rect()
	check("menu fits default 1280x800 viewport",rect.position.x>=0 and rect.position.y>=0 and rect.end.x<=1280 and rect.end.y<=800)
	await screenshot("10-menu-1280")
	var file := FileAccess.open(output_dir+"/ui-verification.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(results,"\t"))
	file.close()
	var ok := true
	for r in results: ok = ok and r.passed
	quit(0 if ok else 1)
