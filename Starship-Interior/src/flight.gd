extends Node3D
## Ship-local interior physics, with the external scene transformed by inverse pose.
## This avoids moving thousands of interior static colliders under a walking player.
var game: Node3D
var world: Node3D
var sky: Node3D
var docks: Dictionary={}
var airlock_barrier: MeshInstance3D
var space_position:=Vector3.ZERO
var yaw:=0.0
var pitch:=0.0
var speed:=0.0
var throttle:=0.0
var dock:="haven"
var cruise:=false
var docking:=false
var docking_port:=""
var save_clock:=0.0
var last_dock:="?"
var held: Dictionary={}
var faulted_save:=false
var route_target:=""
var navigation_leg:="transit"
var hangars: Dictionary={}

func _ready() -> void:
	world=Node3D.new()
	world.name="OrbitalWorld"
	add_child(world)
	sky=Node3D.new()
	add_child(sky)
	game.ship.get_node("SkyStars").reparent(sky)
	game.ship.get_node("OrbitPlanet").reparent(world)
	docks.haven=game.ship.dock_root
	docks.haven.reparent(world)
	for id in game.mission.PORTS:
		if id=="haven":continue
		docks[id]=docks.haven.duplicate()
		world.add_child(docks[id])
		docks[id].position=game.mission.PORTS[id].point
	for id in game.mission.PORTS: build_station(id)
	airlock_barrier=game.ship.box(Vector3(3.35,1.45,0),Vector3(0.16,2.9,2.2),"glass")
	airlock_barrier.visible=false
	game.player.camera.far=30000
	var f: Dictionary=game.mission.data.flight
	space_position=Vector3(f.pos[0],f.pos[1],f.pos[2])
	yaw=float(f.yaw)
	pitch=float(f.pitch)
	dock=f.dock
	update_world()
	update_berths(0,true)
	for hangar in hangars.values():hangar.update_gate(0,true)

func _process(delta: float) -> void:
	if not is_instance_valid(world): return
	update_berths(delta)

func update_berths(delta: float, instant: bool=false) -> void:
	game.ship.get_node("ShipBoarding").update_deployment(not dock.is_empty(),delta,instant)
	for id in docks:
		var approaching: bool=docking and docking_port==id and space_position.distance_to(game.mission.PORTS[id].point)<80
		var state: Label3D=docks[id].get_node("BerthStatus")
		state.text=game.mission.PORTS[id].name+" / K–01\n"+(("已停泊 · 登船梯就位" if game.ship.get_node("ShipBoarding").is_deployed() else "已停泊 · 登船梯展开中") if dock==id else ("准备迎接" if approaching else "机位空闲"))

		if dock==id and is_instance_valid(game.cargo_handling) and game.cargo_handling.waiting_for_person:state.text=game.mission.PORTS[id].name+" / K–01\n货运让行"
	update_boarding_access()

func update_boarding_access() -> void:
	var ready: bool=not dock.is_empty() and game.ship.get_node("ShipBoarding").is_deployed()
	game.ship.doors[1].locked=not ready
	game.mission_props.collision_visibility(airlock_barrier,not ready)

func build_station(id: String) -> void:
	var station:=Node3D.new();station.name=id;world.add_child(station)
	station.position=game.mission.PORTS[id].point
	var art=preload("res://src/station_art.gd").new(game.ship,station)
	art.orbital(id)
	var hangar=preload("res://src/station_hangar.gd").new()
	station.add_child(hangar)
	hangar.setup(game,id,art)
	hangars[id]=hangar
	if id=="meadow":
		var farm=preload("res://src/meadow_station.gd").new(art,game.mission)
		station.set_meta("farm",farm)
		farm.build()
		game.mission.changed.connect(farm.refresh)

func snapshot() -> Dictionary:
	return {"dock":dock,"pos":[space_position.x,space_position.y,space_position.z],"yaw":yaw,"pitch":pitch}

func checkpoint() -> bool:
	if game.mission.data.flight==snapshot() and not game.mission.voyage_dirty: return true
	if game.mission.save_flight(snapshot()):
		faulted_save=false
		return true
	cruise=false
	docking=false
	speed=0
	throttle=0
	if not faulted_save: game.notify("航行存档未写入，飞船已安全停车。已有存档保留，请检查磁盘或关闭其他游戏实例。")
	faulted_save=true
	return false

func target_point() -> Vector3:
	return game.mission.PORTS[target_id()].point

func departure_point() -> Vector3:
	var origin: Vector3=game.mission.PORTS[game.mission.data.economy.market.last_port].point
	# Leave nose-first before turning toward the destination, outside the parked facilities.
	return origin+Vector3(0,0,-300)

func approach_point() -> Vector3:
	var origin: Vector3=game.mission.PORTS[game.mission.data.economy.market.last_port].point
	return target_point()+Vector3(0,0,300 if origin.z>=target_point().z else -300)

func target_id() -> String:
	if game.mission.free_flight() and not dock.is_empty():
		return game.mission.Economy.destination(game.mission.data)
	return game.mission.data.destination

func choose_destination(id: String) -> void:
	if not (game.player.seated or game.orbit.external) or not game.player.active or blocked() or dock.is_empty() or not game.mission.free_flight() or id==dock or not id in game.mission.PORTS: return
	var result: Dictionary=game.mission.choose_destination(id)
	game.notify(result.message)

func distance() -> float:
	return space_position.distance_to(target_point())

func forward() -> Vector3:
	return -Basis.from_euler(Vector3(pitch,yaw,0)).z

func can_launch() -> bool:
	return not dock.is_empty() and game.mission.data.transport and (game.mission.data.stage=="rendezvous" or game.mission.free_flight()) and dock!=target_id() and not game.mission.read_only

func can_travel() -> bool:
	return not game.mission.read_only and game.mission.data.transport and (game.mission.data.stage=="rendezvous" or game.mission.free_flight()) and (dock.is_empty() or can_launch())

func start_journey() -> void:
	if not (game.player.seated or game.orbit.external) or not game.player.active or blocked(): return
	# Idempotent: a second press never cancels the journey or restarts docking.
	if cruise or docking: return
	if not can_travel():
		game.notify(game.mission.objective().text)
		return
	if not dock.is_empty():
		if game.ship.region(game.player.position)=="机库" or game.player.position.x>3.0:
			game.notify("请先通过气闸登舰，再下达航行指令。")
			return
		navigation_leg="depart"
		var previous:=dock
		var destination:=target_id()
		dock=""
		if game.mission.free_flight():
			if not game.mission.depart_free(snapshot(),destination):
				dock=previous
				game.notify("自由航次未能保存，飞船留在原泊位。请检查磁盘或其他游戏实例。")
				return
		elif not checkpoint(): dock=previous; return
		update_world()
	else:
		if not checkpoint(): return
		var approach:=space_position-target_point()
		navigation_leg="arrive" if absf(approach.x)<6 and approach.z*(approach_point().z-target_point().z)>=0 and distance()<350 else ("depart" if space_position.distance_to(game.mission.PORTS[game.mission.data.economy.market.last_port].point)<250 else "transit")
	game.cargo_handling.finish()
	held.clear()
	cruise=true
	throttle=0
	game.notify("正在前往"+game.mission.PORTS[game.mission.data.destination].name+"，到站自动停靠。可离席处理船内事务，X 随时停车。")

func nearest_port() -> String:
	var nearest:="haven"
	for id in game.mission.PORTS:
		if space_position.distance_to(game.mission.PORTS[id].point)<space_position.distance_to(game.mission.PORTS[nearest].point): nearest=id
	return nearest

func can_dock() -> bool:
	return dock.is_empty() and not docking and space_position.distance_to(game.mission.PORTS[nearest_port()].point)<=180 and speed<=12

func command(code: int) -> void:
	if not (game.player.seated or game.orbit.external) or not game.player.active or blocked(): return
	match code:
		KEY_R, KEY_C:
			start_journey()
		KEY_X:
			cruise=false
			docking=false
			throttle=0
			game.notify("制动中；速度归零后保持当前位置。")

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey:
		var code: int=event.physical_keycode
		if code in [KEY_W,KEY_S,KEY_A,KEY_D,KEY_UP,KEY_DOWN] and not blocked(): held[code]=event.pressed
		if event.pressed and not event.echo and code in [KEY_R,KEY_C,KEY_X]: command(code)

func blocked() -> bool:
	return faulted_save or not is_instance_valid(game.hud) or game.hud.menu.visible or game.hud.map_open or (is_instance_valid(game.mission_ui) and game.mission_ui.panel.visible)

func leave_seat() -> void:
	if not cruise and not docking:
		throttle=0
		if speed>0.5: game.notify("已切换自动制动，飞船将停车等待。再次入座可继续驾驶。")
	held.clear()
	checkpoint()

func stop_inputs() -> void:
	held.clear()
	checkpoint()

func _physics_process(delta: float) -> void:
	for hangar in hangars.values():hangar.update_gate(delta)
	if blocked() or not dock.is_empty(): return
	game.mission.advance_voyage(delta)
	if docking:
		var p: Vector3=game.mission.PORTS[docking_port].point
		space_position=space_position.move_toward(p,24*delta)
		yaw=lerp_angle(yaw,0,delta*1.6)
		pitch=move_toward(pitch,0,delta)
		speed=minf(24,space_position.distance_to(p)/delta)
		if space_position.distance_to(p)<0.1:
			space_position=p
			dock=docking_port
			yaw=0
			pitch=0
			docking=false
			speed=0
			if checkpoint(): game.notify("已停靠"+game.mission.PORTS[dock].name+"。"+("点击“卸货结算”即可完成交付。" if game.mission.allowed("deliver") else game.mission.objective().text))
			else: dock=""
	else:
		var turn: float=float(held.get(KEY_A,false))-float(held.get(KEY_D,false))
		# A single launch command automatically stows the stair before thrust or turning.
		# Keep the accepted journey active; the user never needs a second button press.
		if game.ship.get_node("ShipBoarding").extension>.0001:
			speed=0;throttle=0;update_world();return
		var tilt: float=float(held.get(KEY_UP,false))-float(held.get(KEY_DOWN,false))
		var thrust: float=float(held.get(KEY_W,false))-float(held.get(KEY_S,false))
		if (game.player.seated or game.orbit.external) and game.player.active and (turn!=0 or tilt!=0 or thrust!=0):
			cruise=false
			yaw=wrapf(yaw+turn*delta*0.65,-PI,PI)
			pitch=clampf(pitch+tilt*delta*0.45,-0.8,0.8)
			throttle=clampf(throttle+thrust*delta*60,0,180)
		if cruise:
			var waypoint: Vector3=target_point()
			if navigation_leg=="depart":waypoint=departure_point()
			elif navigation_leg=="transit":waypoint=approach_point()
			var offset:=waypoint-space_position
			if navigation_leg!="arrive" and offset.length()<30 and speed<25:
				navigation_leg="transit" if navigation_leg=="depart" else "arrive"
			if offset.length()>0.1:
				var aim_yaw:=atan2(-offset.x,-offset.z)
				var aim_pitch:=atan2(offset.y,Vector2(offset.x,offset.z).length())
				yaw=rotate_toward(yaw,aim_yaw,delta*0.65)
				pitch=move_toward(pitch,clampf(aim_pitch,-0.8,0.8),delta*0.45)
				var aligned:=forward().dot(offset.normalized())>0.97
				throttle=minf(160,sqrt(maxf(0,offset.length()-(125 if navigation_leg=="arrive" else 15))*20)) if aligned else 0
			if navigation_leg=="arrive" and distance()<132 and speed<1:
				cruise=false
				throttle=0
				docking=true
				docking_port=game.mission.data.destination
				held.clear()
				game.notify("已抵达目的地，正在自动对位停靠，无需返回驾驶舱。")
		if not game.player.seated and not game.orbit.external and not cruise: throttle=0
		speed=move_toward(speed,throttle,delta*20)
		var proposed:=space_position+forward()*speed*delta
		var safe:=proposed.length()<18000
		for id in game.mission.PORTS:
			if preload("res://src/station_hangar.gd").obstructs(proposed-game.mission.PORTS[id].point):safe=false
			if preload("res://src/station_blockout.gd").enabled():
				if preload("res://src/station_blockout.gd").obstructs(proposed-game.mission.PORTS[id].point): safe=false
			else:
				var station_center: Vector3=game.mission.PORTS[id].point+Vector3(210,25,-120)
				if proposed.distance_to(station_center)<155: safe=false
		if safe: space_position=proposed
		else:
			speed=0
			throttle=0
			cruise=false
			docking=false
			game.notify("接近空间站结构或航区边界，防撞系统已停车。转向离开，或按 C 重新导航。")
	save_clock+=delta
	if save_clock>=5:
		save_clock=0
		checkpoint()
	update_world()

func update_world() -> void:
	var basis:=Basis.from_euler(Vector3(pitch,yaw,0))
	world.transform=Transform3D(basis,space_position).affine_inverse()
	sky.basis=basis.inverse()
	game.ship.berth_art.set_target(not dock.is_empty() or (docking and distance()<80))
	if dock!=last_dock:
		last_dock=dock
		# Station-local stairs stay physical and move aside; no legacy dock-collider toggles.
		update_boarding_access()

func hangar_camera(wanted: Vector3) -> Vector3:
	var pose:=Transform3D(Basis.from_euler(Vector3(pitch,yaw,0)),space_position)
	for id in game.mission.PORTS:
		var station: Vector3=game.mission.PORTS[id].point
		var local: Vector3=pose*Vector3(0,1,0)-station
		if local.length()>240:continue
		var candidate:=wanted
		if absf(local.x)<20 and local.y> -.3 and local.y<18 and absf(local.z)<44:
			var ray:=wanted-Vector3(0,1,0)
			ray.y=maxf(ray.y,ray.length()*.18)
			var bounded: Vector3=preload("res://src/station_hangar.gd").camera_inside(pose*(Vector3(0,1,0)+ray)-station,local)
			candidate=pose.affine_inverse()*(bounded+station)
		# Keep the ray test through the doorway and outside the hall as well.
		var query:=PhysicsRayQueryParameters3D.create(Vector3(0,1,0),candidate,16)
		query.hit_back_faces=true;query.hit_from_inside=true
		var hit: Dictionary=get_world_3d().direct_space_state.intersect_ray(query)
		if not hit.is_empty():candidate=hit.position+(Vector3(0,1,0)-candidate).normalized()*.45
		# A ray has no thickness: sweep the camera volume to catch grazing beam corners.
		var sweep:=PhysicsShapeQueryParameters3D.new();var sphere:=SphereShape3D.new();sphere.radius=.22
		sweep.shape=sphere;sweep.collision_mask=16;sweep.margin=.02
		sweep.transform=Transform3D(Basis.IDENTITY,Vector3(0,1,0));sweep.motion=candidate-Vector3(0,1,0)
		var travel: PackedFloat32Array=get_world_3d().direct_space_state.cast_motion(sweep)
		if travel[0]<1.0:candidate=Vector3(0,1,0)+sweep.motion*maxf(0,travel[0]-.001)
		return candidate
	return wanted

func status_text() -> String:
	if not dock.is_empty(): return game.mission.PORTS[dock].name
	if docking: return "自动泊靠中"
	return "辅助巡航" if cruise else ("手动航行" if speed>0.5 else "太空悬停")
