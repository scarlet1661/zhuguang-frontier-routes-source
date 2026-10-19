extends "res://scripts/ui_verify.gd"
## Independent fixtures test safety boundaries; the full mission test walks the real route.
const Mission=preload("res://src/mission.gd")

func physics(count: int) -> void:
	for i in count: await physics_frame

func run() -> void:
	var isolated:=false
	output_dir="res://artifacts/flight-v5"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated: quit(2); return
	viewport=SubViewport.new()
	viewport.size=Vector2i(1280,800)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_DISABLED
	root.add_child(viewport)
	game=load("res://src/main.tscn").instantiate()
	game.auto_mode=true
	viewport.add_child(game)
	game.player.testing=true
	Engine.time_scale=8
	await frames(8)
	game.resume()
	game.player.sit(Vector3(-2.2,0.15,-28.4))
	key(KEY_R)
	await physics(3)
	check("departure denied without inspected cargo and permit",game.flight.dock=="haven")
	for action in ["accept","load","load","load","secure","life","power","spare","test","diagnose","isolate","replace","retest","release"]:
		check("fixture setup "+action,game.mission.act(action).ok)
	# A fixture begins the return leg at the destination, preserving real mission guards.
	game.flight.dock="relay"
	game.flight.space_position=Vector3(0,0,-6000)
	game.flight.update_world()
	check("fixture arrival persists",game.flight.checkpoint())
	for action in ["dispatch","handover","settle","next"]: check("return fixture "+action,game.mission.act(action).ok)
	check("next contract reverses route and keeps earnings",game.mission.data.destination=="haven" and game.mission.data.credits==1010)
	for action in ["accept","load","load","load","secure","life","power","spare","test","diagnose","isolate","replace","retest","release"]:
		if not game.mission.act(action).ok: check("return preparations "+action,false)
	key(KEY_R)
	await physics(8)
	check("return launch from second station",game.flight.dock.is_empty() and game.ship.doors[1].locked)
	game.flight.leave_seat()
	game.player.stand()
	game.player.position=Vector3(4.4,0.1,-18)
	game.player.test_direction=Vector3.RIGHT
	await physics(50)
	game.player.test_direction=Vector3.ZERO
	check("flight airlock physically blocks walking outside",game.player.position.x<5.8 and game.player.position.y>-0.3)
	game.player.sit(Vector3(-2.2,0.15,-28.4))
	key(KEY_C)
	for i in 1600:
		await physics_frame
		if not game.flight.cruise: break
	check("reverse autopilot turns 180 degrees and reaches origin",game.flight.distance()<180 and game.flight.speed<1 and absf(game.flight.yaw)>3)
	key(KEY_R)
	for i in 200:
		await physics_frame
		if not game.flight.dock.is_empty(): break
	check("return docking reaches origin and opens airlock",game.flight.dock=="haven" and game.mission.data.flight.dock=="haven" and not game.ship.doors[1].locked)
	game.flight.leave_seat()
	game.player.stand()
	game.player.position=Vector3(4.4,0.1,-18)
	game.player.test_direction=Vector3.RIGHT
	await physics(35)
	game.player.test_direction=Vector3.ZERO
	check("arrived boarding platform has working collision",game.player.position.x>12 and game.player.position.y>-0.3)
	for action in ["dispatch","handover","settle"]: check("return delivery "+action,game.mission.act(action).ok)
	check("two voyages pay exactly once each",game.mission.data.credits==2020 and game.mission.data.paid.size()==2 and not game.mission.act("settle").ok)
	# Collision and persistence-failure fixtures do not touch normal saves.
	game.mission.act("next")
	game.player.sit(Vector3(-2.2,0.15,-28.4))
	game.flight.dock=""
	game.flight.space_position=Vector3(52,25,-120)
	game.flight.yaw=-PI/2
	game.flight.speed=180
	game.flight.throttle=180
	await physics(8)
	check("station collision envelope brakes manual flight",game.flight.speed==0 and game.flight.space_position.x<56)
	game.flight.space_position=Vector3(0,0,-1000)
	game.flight.checkpoint()
	var rival=Mission.new(game.mission.path)
	rival.act("accept")
	game.flight.space_position.z-=10
	game.flight.speed=100
	game.flight.cruise=true
	check("stale flight writer fails safely",not game.flight.checkpoint() and game.flight.speed==0 and not game.flight.cruise)
	check("newer disk progress survives stale flight checkpoint",Mission.new(game.mission.path).data.stage=="loading")
	var file:=FileAccess.open(output_dir+"/safety-results.json",FileAccess.WRITE)
	file.store_string(JSON.stringify(results,"\t"))
	file.close()
	var ok:=true
	for r in results: ok=ok and r.passed
	quit(0 if ok else 1)
