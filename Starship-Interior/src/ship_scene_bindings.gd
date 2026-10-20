extends RefCounted
## Stable node IDs keep mechanisms bound when artists rename/reparent mesh nodes.
## Only the explicit exporter writes this state; normal play never regenerates art.
const ID := "ship_binding_id"
const STATE := "ship_runtime_bindings"

static func nodes(root: Node) -> Array[Node]:
	var result: Array[Node] = [root]
	for child in root.get_children(): result.append_array(nodes(child))
	return result

static func decode(value: Variant, ids: Dictionary, materials: Dictionary) -> Variant:
	if value is Material:
		var material_id: String = value.get_meta("ship_material_id", value.resource_path)
		if not materials.has(material_id): materials[material_id] = value.duplicate()
		return materials[material_id]
	if value is Dictionary:
		if value.has("__ship_node_id"):
			var key: String = value.__ship_node_id
			assert(ids.has(key), "Missing ship mechanism binding: " + key)
			return ids.get(key)
		var result: Dictionary = {}
		for key in value: result[key] = decode(value[key], ids, materials)
		return result
	if value is Array:
		var result: Array = []
		for item in value: result.append(decode(item, ids, materials))
		return result
	return value

static func restore(root: Node) -> void:
	var all := nodes(root)
	var ids: Dictionary = {}
	var materials: Dictionary = {}
	for node in all:
		if node.has_meta(ID): ids[str(node.get_meta(ID))] = node
		if node is MeshInstance3D and node.material_override:
			var material: Material = node.material_override
			if material.has_meta("ship_material_id"):
				materials[str(material.get_meta("ship_material_id"))] = material
	for node in all:
		var state: Dictionary = node.get_meta(STATE, {})
		for key in state:
			var value: Variant = decode(state[key], ids, materials)
			# Assignment into the existing typed container retains GDScript's element type.
			if node.get(key) is Array and value is Array:
				var target: Array = node.get(key)
				target.assign(value)
			elif node.get(key) is Dictionary and value is Dictionary:
				var target: Dictionary = node.get(key)
				target.assign(value)
			else: node.set(key, value)
	# Viewport textures are deliberately reconnected to this instance's displays.
	# They cannot be shared across separately instantiated ships.
	for display in root.cabin.displays.values():
		var material: StandardMaterial3D = display.face.material_override
		material.albedo_texture = display.viewport.get_texture()
		material.emission_texture = material.albedo_texture
	for node in all:
		if node is MeshInstance3D: preload("res://src/ship_finish.gd").configure(node)
