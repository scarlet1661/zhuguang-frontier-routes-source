extends "res://scripts/ui_verify.gd"

func run() -> void:
	var isolated:=false
	output_dir="res://artifacts/flight-v5"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated: quit(2); return
	viewport=SubViewport.new()
	viewport.size=Vector2i(1280,800)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	root.add_child(viewport)
	game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	viewport.add_child(game)
	await frames(12)
	game.resume()
	for action in ["accept","load","load","load","secure","life","power","spare","test","diagnose","isolate","replace","retest","release"]:
		game.mission.act(action)
	game.flight.dock=""
	game.flight.space_position=Vector3(0,0,-5400)
	game.flight.checkpoint()
	game.flight.update_world()
	game.player.sit(Vector3(-2.2,0.15,-28.4))
	await frames(12)
	await screenshot("pilot-station-1280")
	for dimensions in [Vector2i(1024,720),Vector2i(1920,1080)]:
		viewport.size=dimensions
		await frames()
		var r: Rect2=game.flight_ui.panel.get_global_rect()
		check("flight controls fit "+str(dimensions),Rect2(Vector2.ZERO,Vector2(dimensions)).encloses(r))
		await screenshot("pilot-station-%d" % dimensions.x)
	var file:=FileAccess.open(output_dir+"/flight-layout.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(results,"\t"))
	file.close()
	var ok:=true
	for r in results: ok=ok and r.passed
	quit(0 if ok else 1)
