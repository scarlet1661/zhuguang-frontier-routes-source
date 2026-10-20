extends RefCounted
const B = preload("res://src/ship_scene_bindings.gd")
var cache: Dictionary = {}
var differences: Array[String] = []

func digest(bytes: PackedByteArray) -> String:
	var hash := HashingContext.new(); hash.start(HashingContext.HASH_SHA256); hash.update(bytes)
	return hash.finish().hex_encode()

func value_signature(value: Variant) -> Variant:
	if value is Texture2D and not value is ViewportTexture:
		if cache.has(value): return cache[value]
		var image: Image = value.get_image()
		var sig := {"type": value.get_class(), "size": value.get_size(), "pixels": digest(image.get_data()) if image else "missing"}
		cache[value] = sig; return sig
	if value is Resource:
		if cache.has(value): return cache[value]
		var result: Dictionary = {"type": value.get_class()}
		cache[value] = result
		for prop in value.get_property_list():
			if prop.usage & PROPERTY_USAGE_STORAGE and prop.name not in ["resource_path", "resource_name", "resource_local_to_scene", "resource_scene_unique_id", "script"] and not str(prop.name).begins_with("metadata/"):
				result[prop.name] = value_signature(value.get(prop.name))
		return result
	if value is Dictionary:
		var result := {}
		for key in value: result[key] = value_signature(value[key])
		return result
	if value is Array:
		var result := []
		for item in value: result.append(value_signature(item))
		return result
	if typeof(value) >= TYPE_PACKED_BYTE_ARRAY: return {"packed_type": typeof(value), "digest": digest(var_to_bytes(value))}
	return value

func compare(a: Variant, b: Variant, path: String) -> void:
	if differences.size() > 30: return
	if typeof(a) != typeof(b): differences.append(path + " type"); return
	if a is Dictionary:
		if a.size() != b.size(): differences.append(path + " keys"); return
		for key in a:
			if not b.has(key): differences.append(path + "/" + str(key) + " missing")
			else: compare(a[key], b[key], path + "/" + str(key))
	elif a is Array:
		if a.size() != b.size(): differences.append(path + " size"); return
		for i in a.size(): compare(a[i], b[i], path + "/" + str(i))
	elif a is float:
		if not is_equal_approx(a, b) and absf(a - b) > .000002: differences.append(path + " float")
	elif a is Vector2 or a is Vector3 or a is Color or a is Transform3D or a is Basis or a is AABB:
		if not a.is_equal_approx(b): differences.append(path + " value")
	elif a != b: differences.append(path + " value")

func ship_signature(ship: Node) -> Dictionary:
	var result := {}
	var index := 0
	for node in B.nodes(ship):
		if node != ship and (node is WorldEnvironment or node is DirectionalLight3D or node.name in ["SkyStars", "OrbitPlanet"]): continue
		var record: Dictionary = {"type": node.get_class()}
		if node is Node3D: record.transform = node.transform; record.visible = node.visible
		if node is MeshInstance3D:
			record.mesh = value_signature(node.mesh)
			record.material = value_signature(node.material_override)
			record.layers = node.layers
		if node is CollisionObject3D: record.layer = node.collision_layer; record.mask = node.collision_mask
		if node is CollisionShape3D: record.shape = value_signature(node.shape); record.disabled = node.disabled
		if node is Light3D: record.light = [node.light_color, node.light_energy, node.shadow_enabled]
		if node is Label3D: record.label = [node.text, node.font_size, node.pixel_size, node.modulate]
		result[str(index)] = record; index += 1
	return result

func write_workshop(t: SceneTree, ship: Node3D) -> void:
	var header := "[gd_scene load_steps=2 format=3]\n\n[ext_resource type=\"PackedScene\" path=\"res://scenes/ship/kestrel.tscn\" id=\"1_ship\"]\n\n[node name=\"InteriorWorkshop\" type=\"Node3D\"]\neditor_description = \"内饰剖视工作台：仅在这个预览里隐藏外壳、顶板与近侧墙，不改变游戏。实际修改请打开 kestrel.tscn。\"\n\n[node name=\"Kestrel\" parent=\".\" instance=ExtResource(\"1_ship\")]\n"
	var hidden := 0
	for node in B.nodes(ship):
		if not node is MeshInstance3D or not node.mesh or not node.has_meta(B.ID): continue
		var bounds: AABB = node.global_transform * node.mesh.get_aabb()
		if node.layers == 2 or bounds.position.y > 2.28 or (bounds.position.x > 2.65 and bounds.size.y > .9):
			var path: NodePath = ship.get_path_to(node)
			var parent: String = str(path).get_base_dir()
			header += "\n[node name=\"%s\" parent=\"Kestrel%s\"]\nvisible = false\n" % [node.name, "/" + parent if not parent.is_empty() else ""]
			hidden += 1
	var camera := Transform3D(Basis.IDENTITY, Vector3(11,12,-16)).looking_at(Vector3(0,0,-1))
	header += "\n[node name=\"PreviewCamera\" type=\"Camera3D\" parent=\".\"]\ntransform = " + var_to_str(camera) + "\ncurrent = true\n\n[editable path=\"Kestrel\"]\n"
	var path: String = t.output_dir + "/interior_workshop.tscn"
	FileAccess.open(path, FileAccess.WRITE).store_string(header)
	var preview: PackedScene = load(path)
	t.check("editable ship: linked cutaway workshop opens as a real scene", preview != null and hidden > 10)
	if preview:
		var instance := preview.instantiate()
		t.check("editable ship: cutaway stays separate from game", instance.get_node("Kestrel").authored_scene and instance.get_node("PreviewCamera") is Camera3D)
		instance.free()

func run(t: SceneTree) -> void:
	var source: Node3D = preload("res://src/starter_ship.gd").new()
	source.process_mode = Node.PROCESS_MODE_DISABLED; t.viewport.add_child(source)
	await t.frames(3)
	var scene: PackedScene = load("res://scenes/ship/kestrel.tscn")
	var ship: Node3D = scene.instantiate()
	ship.process_mode = Node.PROCESS_MODE_DISABLED; t.viewport.add_child(ship)
	await t.frames(3)
	compare(ship_signature(source), ship_signature(ship), "ship")
	t.check("editable ship: all meshes, surfaces, textures, poses, lights and collisions retained", differences.is_empty(), str(differences))
	var source_environment: Array = []
	var saved_environment: Array = []
	for pair in [[source, source_environment], [ship, saved_environment]]:
		for node in pair[0].get_children():
			if node is WorldEnvironment: pair[1].append(value_signature(node.environment))
			if node is DirectionalLight3D: pair[1].append([node.light_cull_mask, node.light_color, node.light_energy, node.transform, node.shadow_enabled, node.directional_shadow_pancake_size])
	compare(source_environment, saved_environment, "environment")
	t.check("editable ship: environment and exterior sunlight preserved", differences.is_empty(), str(differences))
	t.check("editable ship: original door and upgrade bindings restored", ship.doors.size() == source.doors.size() and ship.cabin.ship == ship and ship.upgrade_art.ship == ship and ship.workbay.ship == ship)
	t.check("editable ship: final hull collision retained", ship.get_node("ExteriorHullCollision").get_meta("collision_ready", false))
	var other: Node3D = scene.instantiate()
	other.process_mode = Node.PROCESS_MODE_DISABLED; t.viewport.add_child(other)
	await t.frames(2)
	t.check("editable ship: independent runtime arrays", ship.doors[0] != other.doors[0] and ship.get_node("ShipBoarding").upper != other.get_node("ShipBoarding").upper)
	t.check("editable ship: independent mutable materials", ship.materials.engine_core != other.materials.engine_core)
	var displays_ok := true
	for id in ship.cabin.displays:
		var display: Dictionary = ship.cabin.displays[id]
		displays_ok = displays_ok and display.face.material_override != other.cabin.displays[id].face.material_override and display.face.material_override.albedo_texture == display.viewport.get_texture()
	t.check("editable ship: each display connected to its own viewport", displays_ok)
	# Artist edit survives packing and gameplay _ready; duplicate only the test instance.
	var edited: Node3D = scene.instantiate()
	var desk: Node3D = edited.get_node("CabinDetail/ConsoleCenterInsert")
	var before: Vector3 = desk.position
	desk.position.y += .05; desk.name = "ArtistEditedWorktop"
	var saved := PackedScene.new()
	t.check("editable ship: artist edit can be saved", saved.pack(edited) == OK)
	var path: String = t.output_dir + "/artist-edit.tscn"
	t.check("editable ship: edited scene written to isolated fixture", ResourceSaver.save(saved, path) == OK)
	edited.free()
	var loaded: Node3D = load(path).instantiate()
	loaded.process_mode = Node.PROCESS_MODE_DISABLED; t.viewport.add_child(loaded)
	await t.frames(2)
	t.check("editable ship: art edit survives runtime initialization", loaded.get_node("CabinDetail/ArtistEditedWorktop").position.is_equal_approx(before + Vector3(0,.05,0)) and not loaded.has_node("CabinDetail/ConsoleCenterInsert"))
	t.check("editable ship: game scene uses editable ship", "res://scenes/ship/kestrel.tscn" in FileAccess.get_file_as_string("res://src/main.tscn"))
	write_workshop(t, ship)
	FileAccess.open(t.output_dir + "/scene-equivalence.json", FileAccess.WRITE).store_string(JSON.stringify({"differences": differences, "compared_nodes": ship_signature(ship).size(), "method": "Headless resource, geometry, collision and runtime binding comparison; not GPU validation"}, "\t"))
	for node in [source, ship, other, loaded]: node.queue_free()
	await t.frames(2)
