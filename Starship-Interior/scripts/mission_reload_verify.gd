extends SceneTree

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated:
		quit(2)
		return
	var game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	root.add_child(game)
	for i in 6: await process_frame
	var ok: bool=game.mission.data.stage=="settled" and game.mission.data.credits==1010 and game.mission.data.paid.size()==1 and not game.ship.cargo_crates[0].visible and not game.mission.allowed("settle") and game.hud.menu.visible
	if game.mission.data.transport:
		ok=ok and game.flight.dock==game.mission.data.destination and game.flight.speed==0 and not game.ship.doors[1].locked
	print("FRESH_PROCESS_SAVE_RELOAD ","PASS" if ok else "FAIL"," stage=",game.mission.data.stage," credits=",game.mission.data.credits," paid=",game.mission.data.paid.size())
	quit(0 if ok else 1)
