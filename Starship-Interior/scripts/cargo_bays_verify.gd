extends RefCounted
const Standard=preload("res://src/cargo_standard.gd")
var t: SceneTree
func check(title: String, ok: bool, detail: String="") -> void:t.check("cargo berths / "+title,ok,detail)

func run(harness: SceneTree) -> void:
	t=harness;var g=t.game;var art=g.mission_props.bay_art
	g.cargo_handling.finish();g.flight.set_process(false);g.flight.set_physics_process(false)
	var original: Dictionary=g.mission.data.duplicate(true)
	var saved: String=FileAccess.get_sha256(g.mission.path)
	var exporter=preload("res://scripts/boarding_animation_export.gd").new()
	var views: Array=[];var empty_ok:=true;var counters:=true;var mesh_clear:=true
	for mode in ["empty24","full24","full32","mixed32"]:
		var d: Dictionary=g.mission.initial();d.stage="available";d.secured=true
		if mode.ends_with("32"):
			for level in [1,2]:d.economy.ledger.append({"kind":"upgrade","key":"hold","level":level})
		if mode!="empty24":d.economy.hold.water.units=32 if mode=="full32" else 24
		if mode=="mixed32":d.stage="ready";d.order_key="bulk";d.loaded=5;d.economy.hold.water.units=12
		g.mission.data=d;g.mission_props.sync();await t.frames(30)
		var manifest: Array=Standard.plan(d)
		for bay in 5:
			var fixture: Dictionary=art.fixtures[bay]
			var enabled: bool=bay not in [2,4] or mode.ends_with("32")
			empty_ok=empty_ok and fixture.root.visible==enabled and fixture.empty.visible==(not g.ship.cargo_crates[bay].visible)
			var filled:=0
			for cell in fixture.bars:filled+=1 if cell.material_override==art.materials.filled else 0
			counters=counters and filled==int(manifest[bay].units)
			if g.ship.cargo_crates[bay].visible:
				for mesh in g.ship.cargo_crates[bay].get_node("Payload").find_children("*","MeshInstance3D",true,false):
					var cargo_box: AABB=mesh.global_transform*mesh.mesh.get_aabb()
					for part in fixture.root.find_children("*","MeshInstance3D",true,false):
						var fixed_box: AABB=part.global_transform*part.mesh.get_aabb()
						var overlap: AABB=cargo_box.intersection(fixed_box)
						mesh_clear=mesh_clear and not (overlap.size.x>.002 and overlap.size.y>.002 and overlap.size.z>.002)
		var triangles: Array=[]
		for mesh in g.ship.find_children("*","MeshInstance3D",true,false):
			if not mesh.mesh or not mesh.is_visible_in_tree() or not mesh.layers&1:continue
			var center: Vector3=mesh.global_transform*mesh.mesh.get_aabb().get_center()
			if center.z>1.8 and center.z<7.4 and absf(center.x)<3.4:triangles.append_array(exporter.triangles(mesh))
		views.append({"mode":mode,"triangles":triangles,"overview":art.overview.text})
		if mode=="full32":
			await t.route([Vector3(0,0,2.8),Vector3(0,0,7.8),Vector3(0,0,8.5),Vector3(0,0,2.8)],"full32 cargo aisle reaches service and returns")
	check("three floor and two optional receivers follow upgrades",empty_ok)
	check("one visible capacity segment per actual unit",counters)
	check("fixed receivers and captive levers clear actual small and large case meshes",mesh_clear)
	art.sync(g.mission.data,Standard.plan(g.mission.data),0);await t.frames(30)
	check("current transfer automatically releases its locks",not art.handles[0].get_meta("closed") and absf(art.handles[0].rotation.y)>1.4)
	art.sync(g.mission.data,Standard.plan(g.mission.data));await t.frames(24)
	check("seated secured cargo automatically closes locks",art.handles[0].get_meta("closed") and absf(art.handles[0].rotation.y)<.01)
	check("capacity overview stays readable in full manifests",art.overview.text.contains("32 / 32U") and art.overview.text.contains("可用 0U"))
	var supported:=true
	for fixture in art.fixtures:
		for part in fixture.root.find_children("*","MeshInstance3D",true,false):
			if not (str(part.name).begins_with("GuideRail") or str(part.name).begins_with("LatchBody") or str(part.name).begins_with("BackStop") or str(part.name).begins_with("SupportBed")):continue
			var bounds: AABB=part.global_transform*part.mesh.get_aabb()
			supported=supported and absf(bounds.position.y-(1.885 if fixture.upper else .23))<.002
	check("all receivers have load-bearing contact with deck or upper tray",supported)
	check("fixtures never rewrite player inventory or balance",saved==FileAccess.get_sha256(g.mission.path))
	check("exterior has four grouped attitude-control banks",g.ship.get_meta("maneuver_ports",0)==12)
	check("installed maneuver nozzle walls bridge the mounting plate and rim",nozzle_walls(g))
	check("modern bridge no longer duplicates order terminals",not g.mission_props.markers.has("bridge") and not g.mission_props.markers.has("observation"))
	var legacy_meshes:=0
	for crate in g.ship.cargo_crates:
		var legacy=crate.get_node_or_null("LegacyCargo")
		if legacy:legacy_meshes+=legacy.find_children("*","MeshInstance3D",true,false).size()
	check("obsolete cargo sculptures no longer build hidden meshes",legacy_meshes==0)
	var exterior: Array=[]
	for mesh in g.ship.find_children("*","MeshInstance3D",true,false):
		if not mesh.mesh or not mesh.is_visible_in_tree() or not mesh.layers&2:continue
		var center: Vector3=mesh.global_transform*mesh.mesh.get_aabb().get_center()
		if center.y> -1.3 and center.y<5 and absf(center.x)<8 and absf(center.z)<13:exterior.append_array(exporter.triangles(mesh))
	FileAccess.open(t.output_dir.path_join("hull-preview.json"),FileAccess.WRITE).store_string(JSON.stringify({"triangles":exterior}))
	FileAccess.open(t.output_dir.path_join("cargo-bays-previews.json"),FileAccess.WRITE).store_string(JSON.stringify({"views":views}))
	var reserved_test: Dictionary=g.mission.initial();reserved_test.stage="loading";reserved_test.order_key="bulk"
	g.mission.data=reserved_test;g.mission_props.sync()
	check("unloaded contract reservation is excluded from available space",art.overview.text.contains("可用 4U") and art.overview.text.contains("待装合同 20U"))
	check("cargo overview sits below service cable covers",art.get_node("CargoOverview").position.y+.26<1.985)
	var path: String=g.mission.path
	var disk: String=FileAccess.get_file_as_string(path)
	var legacy: Dictionary=g.mission.initial();legacy.voyage.legacy=true
	g.mission.data=original
	check("isolated legacy fixture persists through production validator",g.mission.persist(legacy))
	await t.new_game();g=t.game
	check("legacy contract keeps both required physical terminals",g.mission_props.markers.has("bridge") and g.mission_props.markers.has("observation"))
	g.mission.data.voyage.legacy=false;g.mission_props.sync();await t.frames()
	check("ending legacy flow removes terminals and their interaction points",not g.mission_props.markers.has("bridge") and not g.mission_props.terminal_nodes.has("observation") and g.mission_props.nearby(Vector3(1.4,0,-6.2))!="bridge")
	FileAccess.open(path,FileAccess.WRITE).store_string(disk)
	await t.new_game()

func nozzle_walls(g: Node3D) -> bool:
	var faces: Array=[]
	for mesh in g.ship.get_node("ManeuverBanks").find_children("*","MeshInstance3D",true,false):
		var vertices: PackedVector3Array=mesh.mesh.get_faces()
		for i in range(0,vertices.size(),3):faces.append([mesh.to_global(vertices[i]),mesh.to_global(vertices[i+1]),mesh.to_global(vertices[i+2])])
	for side in [-1.0,1.0]:
		for bank in [[Vector3(side*2.88,.35,-8.6),Vector3(side,0,-.1923)],[Vector3(side*6.55,.58,5.65),Vector3(side,0,.14815)]]:
			var n: Vector3=bank[1].normalized();var u:=Vector3.UP;var v:=n.cross(u).normalized()
			for offset in [Vector2(-.18,-.30),Vector2(.18,0),Vector2(-.18,.30)]:
				var center: Vector3=bank[0]+u*offset.x+v*offset.y+n*.08
				for angle in [.19635,1.76715,3.33794,4.90874]:
					var radial: Vector3=u*cos(angle)+v*sin(angle)
					var origin: Vector3=center+radial*.24;var near:=INF
					for f in faces:
						var hit=Geometry3D.segment_intersects_triangle(origin,center,f[0],f[1],f[2])
						if hit!=null:near=minf(near,origin.distance_to(hit))
					if near<.065 or near>.078:return false
	return true
