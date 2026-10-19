extends "res://scripts/berth_verify.gd"
const Blockout=preload("res://src/station_blockout.gd")

func exterior_photo(title: String,yaw_value: float=-.95,elevation_value: float=.35,distance_value: float=34) -> void:
	await super.exterior_photo(title,yaw_value,elevation_value,distance_value)
	if title=="03-clean-flight":
		check("boarding door is closed and locked during flight",game.ship.doors[1].locked and is_zero_approx(game.ship.doors[1].progress))
		var excluded: Array[RID]=[]
		for body in game.flight.airlock_barrier.find_children("*","StaticBody3D",true,false): excluded.append(body.get_rid())
		var closed_shell:=true
		for y in [.12,1.3,2.5]:
			for z in [-1.06,-.93,-.4,0,.4,.93,1.06]:
				var query:=PhysicsRayQueryParameters3D.create(Vector3(6,y,z),Vector3(2.8,y,z))
				query.exclude=excluded
				closed_shell=closed_shell and not game.get_world_3d().direct_space_state.intersect_ray(query).is_empty()
		check("physical door and jambs seal aperture without invisible safety barrier",closed_shell)
		game.hud.hud_visible=false;game.flight_ui.visible=false
		game.orbit.camera.position=Vector3(8,2.2,2.7);game.orbit.camera.look_at(Vector3(3.8,1.35,0))
		await shot("03-airlock-closed-outside")
		game.orbit.camera.position=Vector3(1.4,1.65,-1.5);game.orbit.camera.look_at(Vector3(3.35,1.35,0))
		await shot("03-airlock-closed-inside")
		game.orbit.update_camera();game.hud.hud_visible=true;game.flight_ui.visible=true
	if title not in ["01-docked","06-arrival"]: return
	check("preview mode is explicitly enabled",Blockout.enabled())
	if "--port-blockout" not in OS.get_cmdline_user_args():
		check("preview pack enables layout without launch flags",bool(ProjectSettings.get_setting("port_preview/enabled",false)))
		if "--desktop-release" in OS.get_cmdline_user_args():
			check("desktop release preserves original user profile",str(ProjectSettings.get_setting("application/config/name"))=="逐光：边境航线" and OS.get_user_data_dir().replace("\\","/").ends_with("/Godot/app_userdata/逐光 · 舰内漫游"))
		else:
			check("preview pack uses separate normal save directory",str(ProjectSettings.get_setting("application/config/name"))=="逐光：边境航线 · 港区预览" and OS.get_user_data_dir().replace("\\","/").ends_with("/Godot/app_userdata/逐光 · 港区灰模预览"))
	game.hud.hud_visible=false;game.flight_ui.visible=false
	var caption:=Label.new();viewport.add_child(caption)
	caption.text=game.mission.PORTS[game.flight.dock].name+"  /  港区结构与材质"
	caption.add_theme_font_override("font",game.ship.font);caption.add_theme_font_size_override("font_size",22)
	caption.position=Vector2(24,20)
	var camera: Camera3D=game.orbit.camera
	camera.position=Vector3(-65,65,95);camera.look_at(Vector3(50,13,-15))
	await shot(title+"-overview")
	camera.position=Vector3(-42,25,-48);camera.look_at(Vector3(21,2,-4))
	await shot(title+"-berth")
	camera.position=Vector3(2,3.8,-19);camera.look_at(Vector3(13.8,1.1,-14))
	await shot(title+"-cargo-facility")
	camera.position=Vector3(3,3.5,20);camera.look_at(Vector3(13.8,1.4,16))
	await shot(title+"-shore-services")
	camera.position=Vector3(-2,9,48);camera.look_at(Vector3(32,1,26))
	await shot(title+"-wall-maintenance")
	camera.position=Vector3(57,165,2);camera.look_at(Vector3(57,0,2),Vector3.FORWARD)
	camera.projection=Camera3D.PROJECTION_ORTHOGONAL;camera.size=155
	await shot(title+"-plan")
	camera.position=Vector3(55,23,160);camera.look_at(Vector3(55,23,-12))
	camera.size=150;await shot(title+"-silhouette")
	camera.projection=Camera3D.PROJECTION_PERSPECTIVE
	caption.queue_free()
	game.orbit.update_camera();game.hud.hud_visible=true;game.flight_ui.visible=true
	for id in ["haven","relay"]:
		var station: Node3D=game.flight.world.get_node(NodePath(id))
		check("both stations have compact freight core "+id,station.has_node("FreightCore") and station.has_node("UpperCore"))
		check("both berths have integrated foundation "+id,game.flight.docks[id].has_node("BerthFoundation") and game.flight.docks[id].has_node("DockShoulder"))
		check("station paint survives runtime setup "+id,station.get_node("FreightCore").material_override==game.ship.materials.station_slate)
		check("dock paint survives runtime setup "+id,game.flight.docks[id].get_node("DockShoulder").material_override==game.ship.materials.station_slate)
		var detail: Node=game.flight.docks[id].get_node_or_null("DockCargoFacilities")
		check("cargo and shore facilities loaded from pack "+id,detail!=null and detail.has_node("CargoTransferShutter") and detail.has_node("ShoreServicePanel") and detail.has_node("PressureDoorFrame"))
		var lamps: Array=game.flight.docks[id].find_children("*","SpotLight3D",true,false)
		var bounded: bool=lamps.size()>=3
		for lamp in lamps: bounded=bounded and lamp.light_cull_mask==2 and lamp.spot_range<=22
		check("bounded working lights exclude interior layer "+id,bounded)
		var probe: ReflectionProbe=game.flight.docks[id].get_node_or_null("BerthReflection")
		check("both docks have bounded exterior reflection capture "+id,probe!=null and probe.cull_mask==8 and probe.reflection_mask==2 and probe.update_mode==ReflectionProbe.UPDATE_ONCE and probe.size.x<=32)
		check("static station is captured but ship is excluded "+id,(station.get_node("FreightCore").layers&8)!=0 and (game.ship.berth_art.doors[0].layers&8)==0)
		var core: MeshInstance3D=station.get_node("FreightCore")
		check("station shader bounds configured in metres "+id,core.get_instance_shader_parameter("bounds_min")==core.mesh.get_aabb().position)
		var walls: Array=[]
		for item in station.find_children("*","MeshInstance3D",true,false):
			if item.has_meta("station_wall"): walls.append(item)
		var valid_walls: bool=walls.size()>12
		for item in walls:
			valid_walls=valid_walls and item.get_instance_shader_parameter("panel_span")==item.get_meta("wall_span") and item.mesh.get_surface_count()==1 and (item.layers&8)!=0
		check("wall skins have metre-scaled finish on both stations "+id,valid_walls)
		var used: Array=[]
		for item in detail.find_children("*","MeshInstance3D",true,false):
			if item.material_override is ShaderMaterial and item.material_override.has_meta("surface_finish"):
				used.append(item.material_override.get_shader_parameter("family"))
		check("installed facilities use enamel steel and rubber "+id,used.has(0) and used.has(1) and used.has(4))
	if title=="01-docked":
		check("wall coating rougher than moving enamel surfaces",game.ship.materials.station_slate.get_shader_parameter("base_roughness")>game.ship.materials.station_enamel.get_shader_parameter("base_roughness")+.15)
		for z in [-6200,-6000,-5900,-100,0,100,6000]: check("automatic route excluded from structure volumes "+str(z),not Blockout.obstructs(Vector3(0,0,z)))
		check("main structure stops manual intrusion",Blockout.obstructs(Vector3(55,0,-15)))
		check("ship width protected before shoulder contact",Blockout.obstructs(Vector3(7,0,10)) and not Blockout.obstructs(Vector3(6.9,0,10)))

func shot(title: String) -> void:
	await super.shot(title)
	if title!="07-boarding": return
	if not await route([Vector3(12,0,0)],"walk through clear approach to pressure door"): return
	game.player.face(Vector3(18,1.5,0));await super.shot("09-entry-approach")
	var wear: Array=[]
	for m in game.flight.docks[game.flight.dock].find_children("*","MeshInstance3D",true,false):
		if m.has_meta("contact_wear"): wear.append(m);m.visible=false
	await super.shot("10-entry-without-wear")
	for m in wear: m.visible=true
	if not await route([Vector3(16,0,0)],"walk to grey vestibule without obstruction"): return
	game.player.face(Vector3(18,1.5,0));await super.shot("08-grey-concourse")
	await route([Vector3(10,0,0)],"return across original concourse")
