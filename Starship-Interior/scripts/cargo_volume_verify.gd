extends RefCounted
const P=preload("res://src/cargo_payload.gd")
var t: SceneTree
func check(title: String, ok: bool, detail: String="") -> void:t.check("cargo volume / "+title,ok,detail)

func run(harness: SceneTree) -> void:
	t=harness;var g=t.game
	g.cargo_handling.finish();check("isolated fixture",g.mission.persist(g.mission.initial()))
	check("loaded fixture",g.mission.act("accept").ok and g.mission.act("load").ok)
	await t.new_game();g=t.game
	g.flight.set_process(false);g.flight.set_physics_process(false);g.cargo_handling.set_process(false)
	g.ship.get_node("ShipBoarding").update_deployment(true,0,true);g.player.position=Vector3(0,0,-3.6)
	var h=g.cargo_handling;var hangar=g.flight.hangars[g.flight.dock]
	var disk: String=FileAccess.get_sha256(g.mission.path)
	for module in g.ship.upgrade_art.modules.hold:g.ship.upgrade_art.set_installed(module,true)
	var clear:=true;var static_clear:=true;var contained:=true;var failures: Array=[];var frames: Array=[]
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	for variant in [["relief",1],["relief",2],["relief",4],["relief",8],["bulk",4],["medical",4]]:
		for reverse in [false,true]:
			for slot in 4:
				h.begin(false,[4,4,4,4],[8,8,8,8]);h.jobs.clear();h.jobs.append({"slot":slot,"units":variant[1]});h.job_index=0;h.cargo_order=variant[0];h.unloading=reverse;h.start_case();h.aligning=false;h.grip_time=.45
				for module in g.ship.upgrade_art.modules.hold:g.ship.upgrade_art.set_installed(module,true)
				var samples: Array[float]=[]
				for step in 31:samples.append(h.duration()*step/30.0)
				# Densely sample the tall pallet crossing the telescopic outer guard in both directions.
				if slot==0 and variant==["relief",4]:
					for step in 61:samples.append(h.DURATION-(4.0+step*.025) if reverse else 4.0+step*.025)
				for sample in samples:
					h.elapsed=sample;h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2);await t.frames(2)
					var q:=PhysicsShapeQueryParameters3D.new();q.shape=h.carrier_shape.shape;q.transform=h.carrier_shape.global_transform;q.collision_mask=17;q.margin=.005
					var hits: Array=g.get_world_3d().direct_space_state.intersect_shape(q)
					# Seating on the warehouse floor is intended; only its top contact is exempt.
					hits=hits.filter(func(hit):return not (str(hit.collider.get_path()).contains("WarehouseFloor/") and absf(h.carrier.position.y-h.FLOOR)<.0001))
					if not hits.is_empty():
						clear=false
						if failures.size()<8:failures.append([variant,slot,reverse,h.elapsed,str(hits[0].collider.get_path())])
					# Real generated vertices fit within the queried cargo envelope.
					if sample==0:
						for mesh in h.case_visual.find_children("*","MeshInstance3D",true,false):
							for vertex in mesh.mesh.get_faces():
								var p: Vector3=h.carrier.to_local(mesh.to_global(vertex))
								contained=contained and absf(p.x)<=h.carrier_shape.shape.size.x*.5+.0001 and absf(p.z)<=h.carrier_shape.shape.size.z*.5+.0001 and p.y>=-.001 and p.y<=h.carrier_shape.shape.size.y+.001
				# At release the newly seated full payload must clear rack uprights and neighbours.
				for crate in g.ship.cargo_crates:
					P.apply(crate,g.ship,P.kind(variant[0],slot),int(variant[1]),true);crate.visible=true;g.mission_props.collision_visibility(crate,true)
				await t.frames(2)
				for crate in g.ship.cargo_crates:
					var payload: Node3D=crate.get_node("Payload")
					var body: StaticBody3D=payload.find_children("*","StaticBody3D",true,false)[0]
					var shape: CollisionShape3D=body.get_child(0)
					var probe:=PhysicsShapeQueryParameters3D.new();probe.shape=shape.shape;probe.transform=shape.global_transform;probe.collision_mask=17;probe.exclude=[body.get_rid()];probe.margin=.001
					static_clear=static_clear and g.get_world_3d().direct_space_state.intersect_shape(probe).is_empty()
				if slot==0 and not reverse:
					h.elapsed=5.5;h.pose();hangar.update_gate(1);await t.frames(2)
					var triangles: Array=[]
					for mesh in g.find_children("*","MeshInstance3D",true,false):
						if mesh.mesh and mesh.is_visible_in_tree() and mesh.layers&3 and mesh.global_position.length()<35:triangles.append_array(exporter.triangles(mesh))
					frames.append({"kind":variant[0],"units":variant[1],"triangles":triangles})
	check("all four bays both directions and installed rack clear actual envelope",clear,str(failures))
	var freight=g.ship.get_node("ShipBoarding/ShipFreight")
	h.machinery_pose(4.5);var opened: bool=is_equal_approx(freight.entry_open,1) and is_equal_approx(freight.entry_gate.position.y,.72)
	h.machinery_pose(5.5);check("outer guard rises for entry then closes on supported lift",opened and is_zero_approx(freight.entry_open) and is_equal_approx(freight.entry_gate.position.y,.12))
	# Restore the fixture after deliberately sampling a raised lift before direct timeline tests.
	h.reset_lift(10)
	check("seated payloads clear installed racks and adjacent occupied bays",static_clear)
	check("all mesh vertices including bands and pallet fit checked envelope",contained)
	check("small medium and full loads increase visible bounds",P.spec("trade",1).size.length()<P.spec("trade",2).size.length() and P.spec("trade",2).size.length()<P.spec("trade",4).size.length())
	check("five six seven units have matching visible package counts",P.spec("trade",5).count==5 and P.spec("trade",6).count==6 and P.spec("trade",7).count==7)
	check("supplies group while machinery stays a single large case",P.spec("supplies",4).count==4 and P.spec("supplies",8).count==8 and P.spec("equipment",4).count==1)
	h.finish();g.mission.data.economy.hold.water.units=5;g.mission_props.sync()
	var before: Array=h.snapshot();g.mission.data.economy.hold.water.units=6;g.mission_props.sync();h.begin(false,before);h.elapsed=2;h.pose()
	check("small top-up retains existing stock while new package is en route",g.ship.cargo_crates[3].visible and g.ship.cargo_crates[3].get_node("Payload").get_meta("payload_spec").units==5 and h.case_visual.get_meta("payload_spec").units==1)
	h.finish();g.mission.data.economy.hold.water.units=5;g.mission_props.sync();before=h.snapshot();g.mission.data.economy.hold.water.units=4;g.mission_props.sync();h.begin(true,before);h.grip_time=.45;h.elapsed=1;h.pose()
	check("partial sale carries one small package while four remain grouped",h.case_visual.get_meta("payload_spec").units==1 and h.case_visual.get_meta("payload_spec").count==1 and g.ship.cargo_crates[3].get_node("Payload").get_meta("payload_spec").count==4)
	h.elapsed=h.duration();h.pose();h._process(.001)
	var receipt_ok: bool=h.received.get_child_count()==1 and h.returning
	if receipt_ok:
		var payload: Node3D=h.received.get_child(0).get_child(0)
		var labels: Array=payload.find_children("*","Label3D",true,false)
		receipt_ok=payload.get_meta("payload_spec").units==1 and labels.size()==1 and labels[0].text=="货物 / 1 U"
	check("warehouse receipt preserves sold payload size and label",receipt_ok)
	h._process(h.return_duration()+.01)
	check("partial sale finishes with exact remaining manifest and one receipt",not h.active and h.displayed==h.committed and h.snapshot()[3]==4 and h.received.get_child_count()==1)
	# Mission refresh ends with sync_visibility, so active shipment keeps its captured kind.
	h.begin(false,[0,0,0,0],[],"bulk");g.mission.data.order_key="medical";g.mission_props.sync()
	check("active order type survives authoritative manifest refresh",h.cargo_order=="bulk" and g.ship.cargo_crates[0].get_node("Payload").get_meta("payload_spec").kind=="equipment" and h.case_visual.get_meta("payload_spec").kind=="equipment")
	var roots: int=g.ship.cargo_crates[0].get_child_count()
	for i in 4:P.apply(g.ship.cargo_crates[0],g.ship,"trade",1+i,true)
	check("repeated visual rebuilds retain exactly one payload and legacy root",g.ship.cargo_crates[0].get_child_count()==roots and g.ship.cargo_crates[0].has_node("Payload") and not g.ship.cargo_crates[0].get_node("LegacyCargo").has_node("Payload"))
	check("presentation leaves saved inventory and money unchanged",FileAccess.get_sha256(g.mission.path)==disk)
	FileAccess.open(t.output_dir.path_join("payload-previews.json"),FileAccess.WRITE).store_string(JSON.stringify({"frames":frames}))
	check("restore isolated fixture",g.mission.persist(g.mission.initial()));await t.new_game()
