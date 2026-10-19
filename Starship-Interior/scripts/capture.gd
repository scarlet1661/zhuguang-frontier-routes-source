extends SceneTree

func _initialize() -> void:
	root.unfocusable = true
	root.position = Vector2i(-16000,-16000)
	root.hide()
	call_deferred("run")

func run() -> void:
	var output_dir := ProjectSettings.globalize_path("res://artifacts")
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--capture-output="): output_dir = arg.trim_prefix("--capture-output=")
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1440,900)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.own_world_3d = true
	viewport.msaa_3d = Viewport.MSAA_2X
	root.add_child(viewport)
	var game = load("res://src/main.tscn").instantiate()
	viewport.add_child(game)
	game.auto_mode = true
	game.player.set_physics_process(false)
	game.player.active = false
	game.hud.menu.hide()
	var camera := Camera3D.new()
	game.add_child(camera)
	camera.current = true
	camera.fov = 75
	var shots := [
		["01-exterior",Vector3(27,6,-29),Vector3(0,1,4)],
		["02-bridge",Vector3(0,1.7,-23.5),Vector3(-0.4,1.5,-31)],
		["03-commons",Vector3(0,1.7,5.4),Vector3(-3,1.35,-1)],
		["04-cargo",Vector3(8.3,1.7,9.1),Vector3(0,-0.6,17)],
		["05-crew",Vector3(-3.1,1.7,-10.35),Vector3(-8,1.5,-10)],
		["06-engineering",Vector3(0,1.7,24.1),Vector3(-2,1.4,29.5)],
		["07-observation",Vector3(0,1.7,32),Vector3(0,0.5,43)],
		["11-galley",Vector3(1.5,1.7,4.4),Vector3(7,1.6,-0.7)],
		["12-lounge-detail",Vector3(-3.2,1.65,3.5),Vector3(-7.3,1.4,-1.8)]]
	for shot in shots:
		game.player.position = shot[1]-Vector3(0,1.7,0)
		camera.position = shot[1]
		camera.look_at(shot[2])
		for i in 8: await process_frame
		await RenderingServer.frame_post_draw
		var img := viewport.get_texture().get_image()
		var err := img.save_png(output_dir+"/"+shot[0]+".png")
		print("CAPTURE ",shot[0]," ",img.get_size()," status ",err)
	game.ship.set_emergency(true)
	game.player.position = Vector3(0,0,24.1)
	camera.position = Vector3(0,1.7,24.1)
	camera.look_at(Vector3(-2,1.4,29.5))
	for i in 8: await process_frame
	await RenderingServer.frame_post_draw
	viewport.get_texture().get_image().save_png(output_dir+"/13-emergency.png")
	game.ship.set_emergency(false)
	print("RENDER_STATS objects=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME)," primitives=",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
	game.hud.map_open = true
	for i in 3: await process_frame
	await RenderingServer.frame_post_draw
	viewport.get_texture().get_image().save_png(output_dir+"/08-deck-map.png")
	game.hud.map_open = false
	game.reset_player()
	game.visited.clear()
	game.hud.menu.show()
	camera.position = Vector3(27,6,-29)
	camera.look_at(Vector3(0,1,4))
	for i in 3: await process_frame
	await RenderingServer.frame_post_draw
	viewport.get_texture().get_image().save_png(output_dir+"/00-start.png")
	print("CAPTURE COMPLETE / hidden offscreen viewport, no OS input")
	quit()
