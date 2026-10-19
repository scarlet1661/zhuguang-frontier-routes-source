extends RefCounted
const P=preload("res://src/cargo_payload.gd")
const S=preload("res://src/cargo_standard.gd")
var t: SceneTree
func check(title: String, ok: bool, detail: String="") -> void:t.check("cargo standard / "+title,ok,detail)

func run(harness: SceneTree) -> void:
	t=harness;var g=t.game
	g.cargo_handling.finish();check("isolated fixture",g.mission.persist(g.mission.initial()))
	await t.new_game();g=t.game
	var allocation:=true;var small_fixed:=true;var large_fixed:=true;var supported:=true
	for level in 3:
		for contract in [0,4,8,12,20]:
			for own in range(25+level*4-(20 if contract>0 else 0)):
				var d: Dictionary=g.mission.initial()
				for grade in level:d.economy.ledger.append({"kind":"upgrade","key":"hold","level":grade+1})
				d.order_key="bulk";d.stage="ready" if contract>0 else "available";d.loaded=contract/4;d.economy.hold.water.units=own
				var bins: Array=S.plan(d);var total:=0;var boxes:=0
				for i in 5:
					total+=int(bins[i].units);boxes+=int(bins[i].count)
					allocation=allocation and bins[i].units<=S.BAY_CAPACITY[i]
					for p in bins[i].packages:
						if p.code=="S-1":small_fixed=small_fixed and p.size==S.SMALL and p.units==1
						else:large_fixed=large_fixed and p.size==S.LARGE and p.units==4 and i in S.FLOOR_BAYS
						if p.at.y>.181:
							var base:=false
							for below in bins[i].packages:
								base=base or (absf(below.at.x-p.at.x)<.01 and absf(below.at.z-p.at.z)<.01 and absf(below.at.y+below.size.y+.035-p.at.y)<.001)
							supported=supported and base
				allocation=allocation and total==contract+own and boxes==contract/4+own and (level>=1 or bins[2].units==0) and (level>=2 or bins[4].units==0)
	check("all 24 28 32U mixtures fit exact physical cells",allocation)
	check("S1 fixed dimensions and one unit",small_fixed)
	check("L4 fixed dimensions four units floor only",large_fixed)
	check("every partial trade stack starts on pallet and has support below",supported)
	check("one floor pallet holds eight S1 or two L4",P.spec("trade",8).count==8 and P.spec("equipment",8).count==2 and P.spec("equipment",4).count==1)
	var mixed: Dictionary=g.mission.initial()
	mixed.economy.hold.food.units=8;mixed.economy.ledger.append({"kind":"buy","good":"food","qty":8})
	var food_before: Array=S.plan(mixed)
	mixed.economy.hold.medicine.units=2;mixed.economy.ledger.append({"kind":"buy","good":"medicine","qty":2})
	var mixed_after: Array=S.plan(mixed)
	check("adding second commodity preserves existing bay contents",food_before[3].contents==mixed_after[3].contents and mixed_after[1].contents.any(func(item):return item.get("good","")=="medicine"))
	mixed.economy.ledger.append({"kind":"upgrade","key":"hold","level":1})
	check("buying rack with cargo preserves all original cells",JSON.stringify(mixed_after)==JSON.stringify(S.plan(mixed)))
	mixed.economy.hold.food.units=7;mixed.economy.ledger.append({"kind":"sell","good":"food","qty":1})
	check("partial sale preserves other commodity bay",S.plan(mixed)[1].contents==mixed_after[1].contents)
	var upper_med: Dictionary=P.spec("medical",4,true)
	for item in upper_med.contents:item["good"]="medicine"
	check("medicine label follows upper bay and straps agree",S.label_text(upper_med,4,mixed).contains("药品品质") and S.strapped(upper_med,false))
	for kind in ["greenhouse","medical"]:
		var specialty: Dictionary=g.mission.initial();specialty.stage="ready";specialty.order_key=kind;specialty.loaded=2 if kind=="greenhouse" else 1
		var specialty_bins: Array=S.plan(specialty)
		check("specialty standard cases "+kind,specialty_bins[0].units==(8 if kind=="greenhouse" else 4) and specialty_bins[0].count==(5 if kind=="greenhouse" else 4))
	for trip in 4:
		if g.mission.data.stage=="settled":g.mission.act("next")
		var ok: bool=g.mission.select_order("bulk").ok and g.mission.act("accept").ok and g.mission.act("load").ok
		var dest: String=g.mission.data.destination;var point: Vector3=g.mission.PORTS[dest].point
		ok=ok and g.mission.save_flight({"dock":"","pos":[0,0,0],"yaw":0,"pitch":0}) and g.mission.save_flight({"dock":dest,"pos":[point.x,point.y,point.z],"yaw":0,"pitch":0}) and g.mission.act("deliver").ok
		check("earn upgrade capital "+str(trip),ok)
	for level in 2:check("buy actual expansion "+str(level),g.mission.upgrade(g.mission.Economy.upgrade_quote(g.mission.data,"hold")).ok)
	check("actual full 32U purchase",g.mission.trade(g.mission.Economy.quote(g.mission.data,"water",32,true)).ok)
	check("33rd unit rejected",not g.mission.Economy.quote(g.mission.data,"food",1,true).ok)
	await t.new_game();g=t.game
	g.flight.set_process(false);g.flight.set_physics_process(false);g.cargo_handling.set_process(false)
	g.ship.get_node("ShipBoarding").update_deployment(true,0,true);g.player.position=Vector3(0,0,-3.6)
	var h=g.cargo_handling;var hangar=g.flight.hangars[g.flight.dock]
	var disk: String=FileAccess.get_sha256(g.mission.path)
	check("reload shows exactly32 physical units with upper trays",physical_units(g)==32,str(physical_units(g)))
	var clear:=true;var seated:=true;var contained:=true;var failures: Array=[];var frames: Array=[]
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	var rover_audit=preload("res://scripts/cargo_rover_verify.gd").new();rover_audit.t=t
	var rover_clear:=true
	for kind in ["relief","bulk"]:
		for reverse in [false,true]:
			for slot in 5:
				var full: Array=[8,8,4,8,4];var empty: Array=full.duplicate();empty[slot]=0
				h.begin(reverse,full if reverse else empty,empty if reverse else full,kind);h.aligning=false;h.grip_time=.45
				for module in g.ship.upgrade_art.modules.hold:g.ship.upgrade_art.set_installed(module,true)
				for step in 101:
					h.elapsed=h.duration()*step/100.0;h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2);await t.frames(2)
					var hits: Array=probe(g,h.carrier_shape)
					hits=hits.filter(func(hit):return not (str(hit.collider.get_path()).contains("WarehouseFloor/") and absf(h.carrier.position.y-h.FLOOR)<.0001))
					if not hits.is_empty():
						clear=false
						if failures.size()<14:failures.append([kind,slot,reverse,h.elapsed,str(hits[0].collider.get_path())])
					rover_clear=rover_audit.clear_geometry(h) and rover_clear
					if step==0:
						for mesh in h.case_visual.find_children("*","MeshInstance3D",true,false):
							for vertex in mesh.mesh.get_faces():
								var v: Vector3=h.carrier.to_local(mesh.to_global(vertex));var size: Vector3=h.carrier_shape.shape.size
								contained=contained and absf(v.x)<=size.x*.5+.0001 and absf(v.z)<=size.z*.5+.0001 and v.y>=-.001 and v.y<=size.y+.001
				h.finish();g.mission_props.sync();await t.frames(2)
				for crate in g.ship.cargo_crates:
					var body: StaticBody3D=crate.get_node("Payload").find_children("*","StaticBody3D",true,false)[0]
					seated=seated and probe(g,body.get_child(0),[body.get_rid()]).is_empty()
	check("five bays both directions clear lift doors racks ceiling",clear,str(failures))
	check("upper tray carriage and forks clear racks",rover_clear,str(rover_audit.failures))
	check("full32 seated cargo clears structure and neighbours",seated)
	check("every mesh vertex fits advertised envelope",contained)
	check("presentation leaves saved inventory and money unchanged",FileAccess.get_sha256(g.mission.path)==disk)
	h.finish();h.reset_lift(10)
	if not g.orbit.external:t.key(KEY_V);await t.frames()
	await t.cockpit_controls()
	check("open actual dock market",g.open_dock_services("market"))
	var credits: int=g.mission.data.credits
	var sale: Dictionary=g.perform_commerce("trade",g.mission.Economy.quote(g.mission.data,"water",1,false))
	check("real one unit sale uses one S1 case",sale.ok and h.jobs.size()==1 and h.jobs[0].units==1 and h.case_visual.get_meta("payload_spec").count==1,str(sale))
	var sold_hash: String=FileAccess.get_sha256(g.mission.path)
	for tick in 80:
		if not h.active:break
		h._process(h.return_duration()+.02 if h.returning else h.duration()+.02)
	check("sale completes once with31 units and one warehouse receipt",not h.active and h.received.get_child_count()==1 and g.mission.Economy.units(g.mission.data.economy)==31 and g.mission.data.credits>credits and FileAccess.get_sha256(g.mission.path)==sold_hash)
	check("31 remaining physical units",physical_units(g)==31,str(physical_units(g)))
	check("sell remaining31 through real commerce",g.perform_commerce("trade",g.mission.Economy.quote(g.mission.data,"water",31,false)).ok and h.jobs.size()==5)
	var last_sale: String=FileAccess.get_sha256(g.mission.path)
	if h.approaching:h._process(h.return_duration()+.02)
	var returning_clear:=true;var receipts_clear:=true
	for batch in 5:
		h.grip_time=.45
		for step in 51:
			h.elapsed=h.duration()*step/50.0;h.pose();hangar.update_gate(.2);g.ship.doors[1]._physics_process(.2);await t.frames(2)
			var hits: Array=probe(g,h.carrier_shape)
			hits=hits.filter(func(hit):return not (str(hit.collider.get_path()).contains("WarehouseFloor/") and absf(h.carrier.position.y-h.FLOOR)<.0001))
			receipts_clear=receipts_clear and hits.is_empty()
		h._process(.001)
		var contact: Node3D=h.received.get_child(h.received.get_child_count()-1)
		var duration: float=h.return_duration()
		for step in 26:
			h.return_clock=duration*step/25.0;h.pose();await t.frames(2)
			returning_clear=rover_audit.clear_geometry(h,contact if h.return_clock<.56 else null) and returning_clear
		h._process(.001)
	check("all five receipts and empty returns clear prior cargo and warehouse",receipts_clear and returning_clear,str(rover_audit.failures))
	check("complete31 sale leaves zero units five receipts and one economic write",not h.active and h.received.get_child_count()==5 and physical_units(g)==0 and FileAccess.get_sha256(g.mission.path)==last_sale)
	for variant in [["trade",1],["trade",8],["equipment",4],["equipment",8]]:
		h.begin(false,[0,0,0,0,0],[int(variant[1]),0,0,0,0],"bulk" if variant[0]=="equipment" else "relief");h.aligning=false;h.elapsed=5.5;h.pose();await t.frames(2)
		var triangles: Array=[]
		for mesh in g.find_children("*","MeshInstance3D",true,false):
			if mesh.mesh and mesh.is_visible_in_tree() and mesh.layers&3 and mesh.global_position.length()<35:triangles.append_array(exporter.triangles(mesh))
		frames.append({"kind":variant[0],"units":variant[1],"triangles":triangles})
	FileAccess.open(t.output_dir.path_join("standard-previews.json"),FileAccess.WRITE).store_string(JSON.stringify({"frames":frames}))
	h.finish();check("restore isolated fixture",g.mission.persist(g.mission.initial()));await t.new_game()

func physical_units(g: Node3D) -> int:
	var count:=0
	for crate in g.ship.cargo_crates:
		for node in crate.find_children("Package*","MeshInstance3D",true,false):
			if node.is_visible_in_tree():count+=int(node.get_meta("units",0))
	return count

func probe(g: Node3D, shape: CollisionShape3D, exclude: Array[RID]=[]) -> Array:
	var q:=PhysicsShapeQueryParameters3D.new();q.shape=shape.shape;q.transform=shape.global_transform;q.collision_mask=17;q.exclude=exclude;q.margin=.001
	return g.get_world_3d().direct_space_state.intersect_shape(q)
