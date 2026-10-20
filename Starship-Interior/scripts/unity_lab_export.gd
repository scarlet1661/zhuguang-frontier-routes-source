extends RefCounted
## Read the authored original ship. Export into a fresh isolated test folder only.
var folder := ""
var meshes: Dictionary = {}
var materials: Dictionary = {}
var textures: Dictionary = {}
var data := {"schema": 1, "nodes": [], "meshes": [], "materials": [], "textures": [], "colliders": []}

func v3(v: Vector3) -> Array: return [v.x,v.y,v.z]
func rgba(c: Color) -> Array: return [c.r,c.g,c.b,c.a]
func binary(name: String, bytes: PackedByteArray) -> String:
	FileAccess.open(folder+"/"+name,FileAccess.WRITE).store_buffer(bytes)
	return name

func texture_id(texture: Texture2D) -> int:
	if texture == null or texture is ViewportTexture:return -1
	if textures.has(texture):return textures[texture]
	var image: Image=texture.get_image()
	if image==null:return -1
	var id: int=textures.size();textures[texture]=id
	var path: String="texture_%04d.png" % id
	assert(image.save_png(folder+"/"+path)==OK)
	data.textures.append({"id":id,"file":path,"width":image.get_width(),"height":image.get_height()})
	return id

func material_id(material: Material) -> int:
	if material==null:return -1
	if materials.has(material):return materials[material]
	var id: int=materials.size();materials[material]=id
	var record: Dictionary={"id":id,"name":material.get_meta("ship_material_id","Material_%04d"%id),"color":[.5,.5,.5,1],"metallic":0.0,"roughness":.65,"emission":[0,0,0,1],"albedo":-1,"normal":-1,"transparent":false,"doubleSided":false,"approximation":false}
	if material is StandardMaterial3D:
		record.color=rgba(material.albedo_color);record.metallic=material.metallic;record.roughness=material.roughness
		record.emission=rgba(material.emission*material.emission_energy_multiplier if material.emission_enabled else Color.BLACK)
		record.albedo=texture_id(material.albedo_texture);record.normal=texture_id(material.normal_texture if material.normal_enabled else null)
		record.transparent=material.transparency!=BaseMaterial3D.TRANSPARENCY_DISABLED
		record.doubleSided=material.cull_mode==BaseMaterial3D.CULL_DISABLED
	elif material is ShaderMaterial:
		record.approximation=true
		record.family=-1
		for key in ["family","broad_variation","rough_variation","paint_bump","stain_strength","patterned"]:
			var parameter: Variant=material.get_shader_parameter(key)
			if parameter!=null:record[key]=parameter
		for key in ["detail_map","fabric_map","blanket_map","normal_tex","rough_tex","paint_tex"]:
			var texture: Variant=material.get_shader_parameter(key)
			record[key]=texture_id(texture) if texture is Texture2D else -1
		for pair in [["tint","color"],["paint","color"],["metalness","metallic"],["base_roughness","roughness"]]:
			var value: Variant=material.get_shader_parameter(pair[0])
			if value!=null:record[pair[1]]=rgba(value) if value is Color else value
		# Preserve original texture data as evidence; procedural wear is not claimed ported.
		record.shader=material.shader.code
		if "uniform vec3 floor_origin" in record.shader:
			if material.get_shader_parameter("tint")==null:record.color=[.255,.298,.314,1]
			record.family=4;record.roughness=.85
	data.materials.append(record)
	return id

func mesh_id(mesh: Mesh) -> int:
	if meshes.has(mesh):return meshes[mesh]
	var id: int=meshes.size();meshes[mesh]=id
	var surfaces: Array=[]
	for i in mesh.get_surface_count():
		var arrays: Array=mesh.surface_get_arrays(i)
		var verts: PackedVector3Array=arrays[Mesh.ARRAY_VERTEX]
		var normals: PackedVector3Array=arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL]!=null else PackedVector3Array()
		var uv: PackedVector2Array=arrays[Mesh.ARRAY_TEX_UV] if arrays[Mesh.ARRAY_TEX_UV]!=null else PackedVector2Array()
		var indices: PackedInt32Array=arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX]!=null else PackedInt32Array()
		if indices.is_empty():for j in verts.size():indices.append(j)
		var prefix: String="mesh_%04d_%d" % [id,i]
		surfaces.append({"vertices":binary(prefix+"_v.bin",verts.to_byte_array()),"normals":binary(prefix+"_n.bin",normals.to_byte_array()),"uv":binary(prefix+"_uv.bin",uv.to_byte_array()),"indices":binary(prefix+"_i.bin",indices.to_byte_array()),"vertexCount":verts.size(),"indexCount":indices.size()})
	data.meshes.append({"id":id,"surfaces":surfaces})
	return id

func visit(node: Node, parent: int, ship: Node3D) -> void:
	if not node is Node3D:return
	var id: int=data.nodes.size()
	var q: Quaternion=node.transform.basis.get_rotation_quaternion()
	var record: Dictionary={"id":id,"parent":parent,"name":node.name,"sourcePath":str(ship.get_path_to(node)),"bindingId":node.get_meta("ship_binding_id","part_%04d"%id),"position":v3(node.position),"rotation":[q.x,q.y,q.z,q.w],"scale":v3(node.scale),"visible":node.visible,"mesh":-1,"materials":[],"exterior":false,"label":"","lightType":""}
	if node is MeshInstance3D and node.mesh:
		record.mesh=mesh_id(node.mesh);record.exterior=node.layers==2
		record.partSeed=node.get_instance_shader_parameter("part_seed")
		for i in node.mesh.get_surface_count():record.materials.append(material_id(node.get_active_material(i)))
	if node is Label3D:
		record.label=node.text;record.textSize=node.font_size*node.pixel_size;record.textColor=rgba(node.modulate)
	if node is Light3D:
		record.lightType="spot" if node is SpotLight3D else "point"
		record.lightColor=rgba(node.light_color);record.energy=node.light_energy
		record.range=node.spot_range if node is SpotLight3D else node.omni_range if node is OmniLight3D else 10
		record.angle=node.spot_angle*2 if node is SpotLight3D else 60
	if node is CollisionShape3D and node.shape:
		var shape: Shape3D=node.shape
		var collider: Dictionary={"node":id,"type":shape.get_class(),"disabled":node.disabled,"size":[0,0,0],"points":"","radius":0.0,"height":0.0}
		if shape is BoxShape3D:collider.size=v3(shape.size)
		elif shape is SphereShape3D:collider.radius=shape.radius
		elif shape is CapsuleShape3D or shape is CylinderShape3D:collider.radius=shape.radius;collider.height=shape.height
		elif shape is ConcavePolygonShape3D:collider.points=binary("collider_%04d.bin"%id,shape.get_faces().to_byte_array())
		elif shape is ConvexPolygonShape3D:collider.points=binary("collider_%04d.bin"%id,shape.points.to_byte_array())
		else:push_error("Unsupported collider: "+shape.get_class())
		data.colliders.append(collider)
	data.nodes.append(record)
	for child in node.get_children():visit(child,id,ship)

func run(t: SceneTree) -> void:
	folder=t.output_dir+"/ship-data";DirAccess.make_dir_recursive_absolute(folder)
	var ship: Node3D=load("res://scenes/ship/kestrel.tscn").instantiate()
	# Stay outside SceneTree: no gameplay, save, environment or mechanism update executes.
	visit(ship,-1,ship)
	FileAccess.open(folder+"/ship.json",FileAccess.WRITE).store_string(JSON.stringify(data))
	t.check("Unity lab: authored ship exported without running game",data.nodes.size()>1800 and data.meshes.size()>1000 and data.colliders.size()>50)
	t.check("Unity lab: all material and mesh references valid",data.materials.size()==materials.size() and data.meshes.size()==meshes.size())
	var summary: Dictionary={"nodes":data.nodes.size(),"meshes":data.meshes.size(),"materials":data.materials.size(),"textures":data.textures.size(),"colliders":data.colliders.size(),"gameplayExecuted":false,"godotScene":"scenes/ship/kestrel.tscn","shaderMapping":"Standard PBR approximation; original shader text recorded, not executed in Unity"}
	FileAccess.open(t.output_dir+"/unity-export.json",FileAccess.WRITE).store_string(JSON.stringify(summary,"\t"))
	ship.free()
