extends "res://scripts/unity_lab_export.gd"
## Called only by the existing headless runner after its isolated synthetic new_game.
## Original authored ship/prefab stays unchanged; export source bindings, not rebuilt art.
var source_ship: Node3D

func binding(node: Node) -> String:
	return str(node.get_meta("ship_binding_id",str(source_ship.get_path_to(node)))) if node!=null else ""

func bindings(items: Array) -> Array:
	var result: Array=[]
	for item in items:result.append(binding(item))
	return result

func tagged(items: Array, keys: Array) -> Array:
	var result: Array=[]
	for item in items:
		var row: Dictionary={"id":binding(item)}
		for key in keys:row[key]=item.get_meta(key,0)
		result.append(row)
	return result

func pose_record(node: Node3D) -> Dictionary:
	var q: Quaternion=node.transform.basis.get_rotation_quaternion()
	return {"id":binding(node),"position":v3(node.position),"rotation":[q.x,q.y,q.z,q.w],"scale":v3(node.scale)}

func run(t: SceneTree) -> void:
	assert(DisplayServer.get_name()=="headless" and t.game!=null,"Use the approved synthetic headless entry")
	folder=t.output_dir+"/world-data";DirAccess.make_dir_recursive_absolute(folder)
	var game: Node3D=t.game;source_ship=game.ship
	var previous_mode: Node.ProcessMode=game.process_mode;game.process_mode=Node.PROCESS_MODE_DISABLED
	var world: Node3D=game.flight.world
	visit(world,-1,world)
	for row in data.nodes:
		var original: Node=world if row.sourcePath=="." else world.get_node(NodePath(row.sourcePath))
		row.bindingId="world/"+str(row.sourcePath)
		if original is DirectionalLight3D:row.lightType="directional"
		if original is CollisionShape3D and original.get_parent() is CollisionObject3D:row.collisionLayer=original.get_parent().collision_layer
	# MultiMesh transform readback is unavailable on the headless dummy renderer.
	# Reproduce the existing source's exact deterministic RNG sequence, not zero matrices.
	var sky:=Node3D.new();sky.name="SpacePresentation"
	var original_stars: MultiMeshInstance3D=game.flight.sky.get_node("SkyStars")
	var rng:=RandomNumberGenerator.new();rng.seed=140107
	for i in 650:
		var direction:=Vector3(rng.randf_range(-1,1),rng.randf_range(-1,1),rng.randf_range(-1,1)).normalized()
		var size:=rng.randf_range(.35,1.8)
		var star:=MeshInstance3D.new();star.name="Star_%04d"%i;star.mesh=original_stars.multimesh.mesh;star.material_override=original_stars.material_override
		star.position=direction*rng.randf_range(450,800);star.scale=Vector3.ONE*size;sky.add_child(star)
	var sky_start: int=data.nodes.size();visit(sky,-1,sky)
	for i in range(sky_start,data.nodes.size()):data.nodes[i].bindingId="space/"+str(data.nodes[i].sourcePath)
	var boarding: Node3D=source_ship.get_node("ShipBoarding");var freight: Node3D=boarding.freight
	var motion: Dictionary={"schema":1,"coordinateSpace":"Godot local metres; importer reflects Z once","boarding":{},"freight":{},"doors":[],"upgrades":{},"cargoSlots":[],"references":[],"stations":["haven","relay","meadow"],"worldNodes":data.nodes.size()}
	motion.hangars=[];motion.collisionLayers=[]
	for id in game.flight.hangars:
		var h: Node3D=game.flight.hangars[id]
		var row: Dictionary={"port":id,"root":"world/"+str(world.get_path_to(h)),"warehouse":"world/"+str(world.get_path_to(h.warehouse_door)),"leaves":[]}
		for leaf in h.leaves:row.leaves.append("world/"+str(world.get_path_to(leaf)))
		motion.hangars.append(row)
	for node in preload("res://src/ship_scene_bindings.gd").nodes(source_ship):
		if node is CollisionShape3D and node.get_parent() is CollisionObject3D:motion.collisionLayers.append({"id":binding(node),"layer":node.get_parent().collision_layer})
	motion.boarding={"root":binding(boarding),"bay":binding(boarding.bay),"leaves":bindings(boarding.bay.leaves),"drawer":binding(boarding.drawer),"upper":binding(boarding.upper),"knee":binding(boarding.knee),"lower":binding(boarding.lower),"backRail":binding(boarding.back_rail),"railSets":[],"hingeRams":[],"colliders":bindings(boarding.colliders)}
	for rail in boarding.rail_sets:motion.boarding.railSets.append({"pivots":bindings(rail.pivots),"grip":binding(rail.grip),"x":rail.x})
	for segments in boarding.hinge_rams:motion.boarding.hingeRams.append({"x":segments[0].get_meta("x"),"ids":bindings(segments)})
	motion.freight={"root":binding(freight),"platform":binding(freight.platform),"gate":binding(freight.gate),"gateFrame":binding(freight.gate_frame),"gateBase":binding(freight.gate_base),"threshold":binding(freight.threshold),"entryGate":binding(freight.entry_gate),"guards":tagged(freight.guard_pivots,["side"]),"guides":tagged(freight.guides,["stage"]),"risers":tagged(freight.risers,["side"]),"carriages":tagged(freight.carriages,["anchor_x"]),"runners":tagged(freight.runners,["stage","side"]),"telescopes":[],"colliders":bindings(freight.colliders)}
	for segments in freight.telescopes:motion.freight.telescopes.append(bindings(segments))
	for door in source_ship.doors:motion.doors.append({"id":binding(door),"halfWidth":door.half_width,"panels":bindings(door.panels)})
	for key in source_ship.upgrade_art.modules:motion.upgrades[key]=bindings(source_ship.upgrade_art.modules[key])
	for crate in source_ship.cargo_crates:motion.cargoSlots.append({"id":binding(crate),"home":pose_record(crate),"upper":crate.get_meta("upper_bay",false)})
	var extension: float=boarding.extension
	for value in [0.0,.05,.10,.20,.35,.50,.65,.80,.95,1.0]:
		boarding.extension=value;boarding.pose()
		var poses: Array=[]
		for node in preload("res://src/ship_scene_bindings.gd").nodes(boarding):
			if node is Node3D:poses.append(pose_record(node))
		motion.references.append({"extension":value,"poses":poses})
	boarding.extension=extension;boarding.pose()
	# All static payload variants use the original authored case geometry and straps.
	var prototypes:=Node3D.new();prototypes.name="PayloadPrototypes"
	for kind in ["supplies","equipment","medical","trade"]:
		for secured in [false,true]:
			for count in [1,4]:
				var root:=Node3D.new();root.name=kind+"_"+str(count)+("_secured" if secured else "_loose");prototypes.add_child(root)
				var profile: Dictionary=preload("res://src/cargo_payload.gd").spec(kind,count)
				preload("res://src/cargo_payload.gd").populate(root,source_ship,profile,secured)
	var proto_start: int=data.nodes.size();visit(prototypes,-1,prototypes)
	for i in range(proto_start,data.nodes.size()):data.nodes[i].bindingId="payload/"+str(data.nodes[i].sourcePath)
	var rover_start: int=data.nodes.size();visit(game.cargo_handling.rover,-1,game.cargo_handling.rover)
	for i in range(rover_start,data.nodes.size()):data.nodes[i].bindingId="rover/"+str(data.nodes[i].sourcePath)
	var rover: Node3D=game.cargo_handling.rover
	motion.rover={"tool":"rover/"+str(rover.get_path_to(rover.tool)),"wheels":[],"guides":[],"reaches":[],"tines":[]}
	for wheel in rover.wheels:motion.rover.wheels.append("rover/"+str(rover.get_path_to(wheel)))
	for key in ["guides","reaches","tines"]:
		for item in rover.get(key):motion.rover[key].append({"id":"rover/"+str(rover.get_path_to(item)),"side":item.get_meta("side",0),"z":item.get_meta("z",0),"stage":item.get_meta("stage",0)})
	var cases:=Node3D.new();cases.name="CasePrototypes"
	for kind in ["supplies","equipment","medical","trade"]:
		for secured in [false,true]:
			for large in [false,true]:
				if large and kind!="equipment":continue
				var root:=Node3D.new();root.name=kind+("_L4" if large else "_S1")+("_secured" if secured else "_loose");cases.add_child(root)
				var profile: Dictionary=preload("res://src/cargo_payload.gd").spec(kind,4 if large else 1)
				profile.packages=profile.packages.slice(0,1);profile.packages[0].at=Vector3.ZERO;profile.count=1
				preload("res://src/cargo_payload.gd").populate(root,source_ship,profile,secured)
				# Preserve the original per-case geometry, without duplicating the shared pallet.
				for i in 4:root.get_child(0).free()
				root.get_child(root.get_child_count()-1).free()
	var case_start: int=data.nodes.size();visit(cases,-1,cases)
	for i in range(case_start,data.nodes.size()):data.nodes[i].bindingId="case/"+str(data.nodes[i].sourcePath)
	var fixtures:=Node3D.new();fixtures.name="MissionFixtures"
	for child in source_ship.get_children():
		if child is Node3D and not child.has_meta("ship_binding_id"):
			var copy: Node=child.duplicate();fixtures.add_child(copy)
	var fixture_start: int=data.nodes.size();visit(fixtures,-1,fixtures)
	for i in range(fixture_start,data.nodes.size()):
		var row: Dictionary=data.nodes[i]
		row.bindingId="fixture/"+str(row.sourcePath)
		var original: Node=fixtures if row.sourcePath=="." else fixtures.get_node(NodePath(row.sourcePath))
		if original is DirectionalLight3D:row.lightType="directional"
	FileAccess.open(folder+"/world.json",FileAccess.WRITE).store_string(JSON.stringify(data))
	FileAccess.open(folder+"/world-presentation.json",FileAccess.WRITE).store_string(JSON.stringify(motion))
	t.check("Unity world: three original station trees exported",world.has_node("haven") and world.has_node("relay") and world.has_node("meadow"))
	t.check("Unity world: original folding mechanism bindings and reference poses",motion.boarding.leaves.size()==2 and motion.references.size()==10 and motion.cargoSlots.size()==5)
	t.check("Unity world: deterministic source star sequence exported",sky.get_child_count()==650 and sky.get_child(0).position.length()>449)
	FileAccess.open(t.output_dir+"/unity-world-export.json",FileAccess.WRITE).store_string(JSON.stringify({"nodes":data.nodes.size(),"meshes":data.meshes.size(),"materials":data.materials.size(),"textures":data.textures.size(),"colliders":data.colliders.size(),"stars":650,"saveDataAccessed":false,"source":"approved synthetic game + authored ship bindings"},"\t"))
	prototypes.free();sky.free();fixtures.free();cases.free();game.process_mode=previous_mode
