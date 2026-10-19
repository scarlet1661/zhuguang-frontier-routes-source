extends "res://scripts/mission_verify.gd"
## Surface review in a hidden real renderer, followed by actual cockpit / boarding traversal.
func outside_meshes(node: Node, found: Array) -> void:
	if node is MeshInstance3D and node.layers==2: found.append(node)
	for child in node.get_children(): outside_meshes(child,found)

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
	Engine.time_scale=1
	game.hud.hud_visible=false
	key(KEY_V)
	await frames()
	game.orbit.orbit_yaw=-.95
	game.orbit.elevation=.58
	game.orbit.distance=32
	game.orbit.update_camera()
	await shot("01-forward")
	game.orbit.orbit_yaw=2.35
	game.orbit.update_camera()
	await shot("02-aft")
	var camera: Camera3D=game.orbit.camera
	# Close render views reveal actual panel thickness and boarding-aperture clearance.
	camera.position=Vector3(-7,5,19)
	camera.look_at(Vector3(0,1,10))
	await shot("12-stern-service")
	camera.position=Vector3(-10,12,1)
	camera.look_at(Vector3(-1.7,2.6,4.6))
	await shot("10-armor-close")
	camera.position=Vector3(8,4,-2)
	camera.look_at(Vector3(3.3,1.6,0))
	await shot("11-airlock-surface")
	var armor: Node3D=game.ship.get_node("HullArmor")
	# Exterior detailing must never leak through the first-person ceiling / interior walls.
	var outside_only:=true
	for item in armor.get_children(): outside_only=outside_only and item.layers==2
	check("surface geometry uses exterior visibility layer",outside_only)
	check("new coating resources loaded from package",armor.get_node("Finish_blue").material_override is ShaderMaterial)
	var metrics:={"main_plates":armor.get_meta("replaceable_plates",0),"main_material_batches":armor.get_child_count(),"draw_calls_in_frame":RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),"triangles_in_frame":RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)}
	var report:=FileAccess.open(output_dir.path_join("surface-metrics.json"),FileAccess.WRITE)
	report.store_string(JSON.stringify(metrics,"\t"))
	report.close()
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL
	camera.size=28
	camera.position=Vector3(0,35,0)
	camera.look_at(Vector3.ZERO,Vector3.FORWARD)
	await shot("03-top")
	camera.position=Vector3(-40,2,0)
	camera.look_at(Vector3(0,2,0))
	await shot("04-side")
	camera.position=Vector3(0,2,-40)
	camera.look_at(Vector3(0,2,0))
	camera.size=18
	await shot("05-front")
	# Remove texture, paint and lighting cues to judge the underlying silhouette alone.
	var meshes: Array=[]
	outside_meshes(game.ship,meshes)
	var originals: Array=[]
	var clay:=StandardMaterial3D.new()
	clay.albedo_color=Color("858e98")
	clay.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	clay.cull_mode=BaseMaterial3D.CULL_DISABLED
	for item in meshes:
		originals.append(item.material_override)
		item.material_override=clay
	camera.cull_mask=2
	camera.size=28
	camera.position=Vector3(0,35,0)
	camera.look_at(Vector3.ZERO,Vector3.FORWARD)
	await shot("06-silhouette-top")
	camera.position=Vector3(-40,2,0)
	camera.look_at(Vector3(0,2,0))
	await shot("07-silhouette-side")
	for i in meshes.size(): meshes[i].material_override=originals[i]
	camera.cull_mask=1048575
	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	key(KEY_V)
	await frames()
	Engine.time_scale=4
	if not await route([Vector3(0,0,0),Vector3(0,0,-5.9)],"enter resized cockpit"): return finish()
	key(KEY_E)
	await frames()
	check("resized cockpit seat is usable",game.player.seated)
	await shot("08-seated")
	key(KEY_E)
	await frames()
	# Stress the new low roof with a stronger-than-player upward impulse.
	# Collision is still resolved by CharacterBody3D, without OS input or teleporting.
	game.player.velocity.y=6.5
	var hit_roof:=false
	var peak: float=game.player.position.y
	for i in 60:
		await physics_frame
		peak=maxf(peak,game.player.position.y)
		hit_roof=hit_roof or game.player.is_on_ceiling()
	check("lower cockpit ceiling physically blocks upward movement",hit_roof and peak<.76,str(peak))
	check("character lands after roof contact",game.player.is_on_floor())
	var bridge: Vector3=game.mission_props.STATIONS.bridge.point
	if not await route([Vector3(0,0,-5.9),bridge],"reach dispatch beside pilot"): return finish()
	if not await open_station("bridge"): return finish()
	await close_station()
	if not await route([Vector3(0,0,-5.9),Vector3(0,0,0),Vector3(10,0,0)],"walk through extended boarding bridge"): return finish()
	game.player.face(Vector3(0,1,0))
	await shot("09-boarding")
	if not await route([Vector3(0,0,0),Vector3(0,0,8.4)],"return through all four compartments"): return finish()
	finish()
