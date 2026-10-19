extends "res://scripts/berth_verify.gd"
## Complete transport/boarding journey, plus views of both ports in actual world transforms.

func exterior_photo(title: String, yaw_value: float=-.95, elevation_value: float=.35, distance_value: float=34) -> void:
	await super.exterior_photo(title,yaw_value,elevation_value,distance_value)
	if title not in ["01-docked","06-arrival"]: return
	game.hud.hud_visible=false;game.flight_ui.visible=false
	game.orbit.camera.position=Vector3(-40,38,-55)
	game.orbit.camera.look_at(Vector3(21,0,-2))
	await shot(title+"-port")
	game.orbit.camera.position=Vector3(-25,55,150)
	game.orbit.camera.look_at(Vector3(155,27,-88))
	await shot(title+"-station")
	game.orbit.camera.position=Vector3(8,8,-17)
	game.orbit.camera.look_at(Vector3(23,1.5,0))
	await shot(title+"-terminal")
	for id in ["haven","relay"]:
		var labels: Array=game.flight.world.get_node(NodePath(id)).find_children("*","Label3D",false,false)
		check("identity label stays at its own station "+id,labels.size()==1 and labels[0].position.is_equal_approx(Vector3(42.98,8.5,-7.5)) and labels[0].text.contains(game.mission.PORTS[id].name.split(" · ")[0]))
	if title=="01-docked": verify_transformed_factory()
	game.orbit.update_camera();game.flight_ui.visible=true;game.hud.hud_visible=true

func verify_transformed_factory() -> void:
	var holder:=Node3D.new();game.add_child(holder)
	holder.position=Vector3(12,8,-6000);holder.rotation=Vector3(.2,.6,.1)
	var art=preload("res://src/station_art.gd").new(game.ship,holder)
	for endpoint in [Vector3(0,6,0),Vector3(5,2,-3)]:
		art.beam(Vector3.ZERO,endpoint,.2)
		var part: Node3D=holder.get_child(holder.get_child_count()-1)
		var expected: Vector3=(holder.to_global(endpoint)-holder.to_global(Vector3.ZERO)).normalized()
		check("translated rotated beam aims at actual endpoint",(-part.global_basis.z).dot(expected)>.99999)
	art.lamp(Vector3(0,4,0),Vector3(8,0,0),Color.WHITE,1,10,50)
	var light: SpotLight3D=holder.get_child(holder.get_child_count()-1)
	var toward: Vector3=(holder.to_global(Vector3(8,0,0))-light.global_position).normalized()
	check("translated light aim and exterior layer correct",(-light.global_basis.z).dot(toward)>.99999 and light.light_cull_mask==2)
	holder.queue_free()

func shot(title: String) -> void:
	await super.shot(title)
	if title!="07-boarding": return
	if not await route([Vector3(16.1,0,0)],"walk through covered concourse"): return
	if not await walk(Vector3(13.8,0,0)): return
	game.player.face(Vector3(18,1.5,0));await super.shot("08-concourse")
	game.player.face(Vector3(0,1,0));await super.shot("09-concourse-ship")
	await route([Vector3(10,0,0)],"concourse return remains clear")
