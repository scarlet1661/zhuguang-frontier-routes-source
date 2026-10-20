extends RefCounted
## One-time, explicit migration via the approved headless harness. Never runs in play/editor.
const Bindings = preload("res://src/ship_scene_bindings.gd")
var ids: Dictionary = {}
var resources: Dictionary = {}
var output := ""
var errors: Array[String] = []

func encode(value: Variant) -> Variant:
	if value is Node:
		if not ids.has(value):
			errors.append("Reference outside ship: " + str(value)); return null
		return {"__ship_node_id": ids[value]}
	if value is Dictionary:
		var result: Dictionary = {}
		for key in value: result[key] = encode(value[key])
		return result
	if value is Array:
		var result: Array = []
		for item in value: result.append(encode(item))
		return result
	if value is Object and not value is Resource:
		errors.append("Unsupported runtime reference: " + str(value)); return null
	return value

func externalize(value: Variant) -> void:
	if value is Array or value is Dictionary:
		for item in (value.values() if value is Dictionary else value): externalize(item)
		return
	# ImageTexture exposes a fresh Image wrapper per property read. Externalizing
	# that transient wrapper produces invalid resource-table indices on binary load.
	if not value is Resource or value is Script or value is ViewportTexture or value is Image: return
	var res: Resource = value
	if resources.has(res): return
	resources[res] = resources.size()
	if res is Material: res.resource_local_to_scene = true
	for prop in res.get_property_list():
		if prop.usage & PROPERTY_USAGE_STORAGE and prop.name not in ["script", "resource_path"]:
			externalize(res.get(prop.name))
	var suffix := "tres" if res is Material or res is Shader else "res"
	var path := output + "/resources/%s_%04d.%s" % [res.get_class(), resources[res], suffix]
	if res is Material: res.set_meta("ship_material_id", path.get_file().get_basename())
	var error := ResourceSaver.save(res, ProjectSettings.globalize_path(path), ResourceSaver.FLAG_COMPRESS if suffix == "res" else 0)
	if error != OK: errors.append("Resource save failed: " + path + " " + str(error))
	res.take_over_path(path)

func run(t: SceneTree) -> void:
	output = "res://scenes/ship"
	var directory_error := DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(output + "/resources"))
	if directory_error != OK:
		t.check("editable ship: export directory created", false); return
	var ship: Node3D = preload("res://src/starter_ship.gd").new()
	ship.name = "Kestrel"
	ship.process_mode = Node.PROCESS_MODE_DISABLED
	t.viewport.add_child(ship)
	await t.frames(3) # Deferred final hull collision must exist before capture.
	# Sky is not part of the ship and its MultiMesh cannot be captured by the dummy renderer.
	for node in ship.get_children():
		if node is WorldEnvironment or node is DirectionalLight3D or node.name in ["SkyStars", "OrbitPlanet"]:
			ship.remove_child(node); node.free()
	var all := Bindings.nodes(ship)
	for i in all.size():
		var node := all[i]
		ids[node] = "n%05d" % i
		node.set_meta(Bindings.ID, ids[node])
		if node != ship: node.owner = ship
		for group in node.get_groups():
			if not str(group).begins_with("_"):
				node.remove_from_group(group); node.add_to_group(group, true)
	# Capture variables declared on each script, including inherited ship fields.
	for node in all:
		if not node.get_script(): continue
		var state: Dictionary = {}
		for prop in node.get_script().get_script_property_list():
			if prop.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and prop.name not in ["authored_scene", "script"]:
				state[prop.name] = encode(node.get(prop.name))
		node.set_meta(Bindings.STATE, state)
	# Material surfaces keep their original resource relationships; fonts/textures are
	# external binary resources to avoid embedding megabytes in the editable text scene.
	for node in all:
		if node is MeshInstance3D and node.material_override is StandardMaterial3D:
			var mat: StandardMaterial3D = node.material_override
			if mat.albedo_texture is ViewportTexture:
				mat.albedo_texture = null; mat.emission_texture = null
		for prop in node.get_property_list():
			if prop.usage & PROPERTY_USAGE_STORAGE and prop.name != "script": externalize(node.get(prop.name))
	ship.authored_scene = true
	ship.process_mode = Node.PROCESS_MODE_INHERIT
	var packed := PackedScene.new()
	t.check("editable ship: all runtime references serializable", errors.is_empty())
	for error in errors: print("EXPORT_ERROR ", error)
	t.check("editable ship: complete tree packed", packed.pack(ship) == OK)
	t.check("editable ship: scene saved", ResourceSaver.save(packed, ProjectSettings.globalize_path(output + "/kestrel.tscn")) == OK)
	var report := {"nodes": all.size(), "resources": resources.size(), "errors": errors, "scripts": []}
	for node in all:
		if node.get_script(): report.scripts.append({"path": str(ship.get_path_to(node)), "script": node.get_script().resource_path, "fields": node.get_meta(Bindings.STATE).keys()})
	FileAccess.open(t.output_dir + "/ship-export.json", FileAccess.WRITE).store_string(JSON.stringify(report, "\t"))
	ship.queue_free()
