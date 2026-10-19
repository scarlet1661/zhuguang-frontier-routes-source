extends "res://scripts/mission_verify.gd"

func look(target: Vector3) -> void:
	game.player.face(target)
	game.player.camera.look_at(target)

func run() -> void:
	var isolated:=false
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-output="): output_dir=arg.trim_prefix("--capture-output=")
		if arg.begins_with("--mission-save=") and arg.contains("artifacts/"): isolated=true
	if not isolated or output_dir.is_empty(): quit(2); return
	output_dir=ProjectSettings.globalize_path(output_dir)
	DirAccess.make_dir_recursive_absolute(output_dir)
	viewport=SubViewport.new()
	viewport.size=Vector2i(1600,1000)
	viewport.own_world_3d=true
	viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
	viewport.msaa_3d=Viewport.MSAA_4X
	root.add_child(viewport)
	await new_game()
	game.hud.hud_visible=false
	look(Vector3(-2.4,1.25,-1.4))
	await shot("01-habitat")
	if not await route([Vector3(0,0,0),Vector3(-1.15,0,.65)],"approach contract and galley"): return finish()
	look(Vector3(-2.5,1.14,.5))
	await shot("02-galley")
	if not await open_station("contracts"): return finish()
	await close_station()
	if not await route([Vector3(0,0,.65),Vector3(0,0,-2.3),Vector3(-1.3,0,-2.3)],"approach bunk journal"): return finish()
	look(Vector3(-2.4,1,-2))
	await shot("03-bunk")
	if not await open_station("crew"): return finish()
	await close_station()
	if not await route([Vector3(0,0,-2.3),Vector3(1.3,0,-2.3)],"approach folding desk"): return finish()
	look(Vector3(2.8,1.2,-2.4))
	await shot("04-desk")
	if not await route([Vector3(0,0,-2.3),Vector3(0,0,-5.2)],"walk into cockpit"): return finish()
	look(Vector3(0,1.1,-8.1))
	await shot("05-cockpit-entry")
	key(KEY_E)
	await frames()
	check("new seat can be entered",game.player.seated)
	await shot("06-pilot-forward")
	look(Vector3(0,1.17,-8.4))
	await shot("07-pilot-instruments")
	var cabin: Node3D=game.ship.cabin
	cabin.refresh_displays()
	check("helm reports actual stationary state",cabin.displays.helm.labels[1].text.begins_with("0 m/s") and cabin.displays.helm.labels[1].text.contains("已停靠"))
	check("crew display reports current balance",cabin.displays.desk.labels[1].text==str(game.mission.data.credits)+" CR")
	# Instrument state probes use a detached data copy and restore it before any game tick/save.
	var original: Dictionary=game.mission.data
	var fixture: Dictionary=original.duplicate(true)
	fixture.order_key="medical"
	fixture.loaded=1
	fixture.stage="rendezvous"
	fixture.voyage.event="pump"
	fixture.voyage.resolved=false
	fixture.voyage.temperature=11.5
	fixture.credits=1234
	game.mission.data=fixture
	cabin.refresh_displays()
	check("systems screen shows actual cold-chain fault",cabin.displays.cargo.labels[1].text=="冷链报警" and cabin.displays.cargo.labels[2].text.contains("11.5"))
	check("crew monitor updates from account state",cabin.displays.desk.labels[1].text=="1234 CR")
	game.mission.data=original
	cabin.refresh_displays()
	key(KEY_E)
	await frames()
	check("standing restores the safe approach point",not game.player.seated and game.player.position.z> -6.2)
	game.player.velocity.y=6.5
	var hit_roof:=false
	var peak: float=game.player.position.y
	for i in 60:
		await physics_frame
		peak=maxf(peak,game.player.position.y)
		hit_roof=hit_roof or game.player.is_on_ceiling()
	check("fitted ceiling stops jump before camera clips trim",hit_roof and peak<.68 and game.player.is_on_floor())
	if not await route([Vector3(0,0,-5.9),game.mission_props.STATIONS.bridge.point],"reach dispatch past seat and cabinets"): return finish()
	if not await open_station("bridge"): return finish()
	await close_station()
	look(Vector3(-.35,1.15,-7.65))
	await shot("09-cockpit-quarter")
	if not await route([Vector3(0,0,-5.9),Vector3(0,0,0),Vector3(10,0,0)],"walk through habitat and side airlock"): return finish()
	if not await route([Vector3(0,0,0),Vector3(0,0,8.4)],"continue into freight and service"): return finish()
	key(KEY_V)
	await frames()
	game.orbit.orbit_yaw=-.95
	game.orbit.elevation=.58
	game.orbit.distance=32
	game.orbit.update_camera()
	await shot("08-exterior-preserved")
	finish()
