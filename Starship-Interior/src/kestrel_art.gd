extends RefCounted
## Original K-01 mesh work. CC0 surface maps are documented in assets/pbr/LICENSE.txt.
static var textures: Dictionary = {}
const HullSurface = preload("res://src/hull_surface.gd")
const HullCollision = preload("res://src/hull_collision.gd")

static func texture(file: String) -> Texture2D:
	if textures.has(file): return textures[file]
	var img := Image.new()
	var error := img.load_jpg_from_buffer(FileAccess.get_file_as_bytes("res://assets/pbr/"+file))
	if error != OK:
		push_error("Missing Kestrel surface map: "+file)
		return null
	img.generate_mipmaps()
	var result := ImageTexture.create_from_image(img)
	textures[file] = result
	return result

static func palette(s: Node3D) -> void:
	var normal := texture("blue_metal_plate_nor_gl_2k.jpg")
	var rough := texture("blue_metal_plate_rough_2k.jpg")
	for key in ["hull","ochre","white","wall","navy","dark","trim"]:
		var m: StandardMaterial3D = s.materials[key]
		m.normal_enabled = true
		m.normal_texture = normal
		m.normal_scale = .28 if key in ["white","trim"] else .48
		m.roughness_texture = rough
		m.roughness = 1.0
		m.uv1_triplanar = true
		m.uv1_triplanar_sharpness = 8
		m.uv1_scale = Vector3.ONE * .4
		m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	s.materials.hull.albedo_color = Color("b9bab0")
	s.materials.hull.metallic = .12
	# Painted cargo shoulders must remain readable under a grazing star light.
	s.materials.hull.roughness_texture = null
	s.materials.hull.roughness = .76
	s.materials.white.albedo_color = Color("a7aaa1")
	s.materials.white.metallic = .08
	s.materials.navy.albedo_texture = texture("blue_metal_plate_diff_2k.jpg")
	s.materials.navy.albedo_color = Color("8a949a")
	s.materials.navy.metallic = .25
	s.materials["ship_metal"] = s.materials.navy.duplicate()
	s.materials.ship_metal.albedo_color = Color("e4e8e4")
	s.materials.ship_metal.metallic = .38
	s.materials.ochre.albedo_color = Color("9b6235")
	s.materials.ochre.metallic = .12
	s.materials.trim.albedo_color = Color("66717b")
	s.materials.trim.metallic = .88
	s.materials.trim.roughness = .7
	for key in ["cloth","cushion","blanket","felt"]:
		var m: StandardMaterial3D = s.materials[key]
		m.normal_texture = texture("fabric_pattern_05_nor_gl_1k.jpg")
		m.normal_scale = .65
		m.roughness_texture = texture("fabric_pattern_05_rough_1k.jpg")
		m.roughness = 1
		m.uv1_scale = Vector3.ONE * 3
	s.materials.blanket.albedo_texture = texture("fabric_pattern_05_col_01_1k.jpg")
	s.materials.blanket.albedo_color = Color("b9b4a1")
	s.material("stitch","ada38d",0,.94)
	s.material("copper","846044",.78,.46)
	s.material("ink","273333",0,.95)
	s.material("ivory","c9c7b8",0,.84)
	s.material("recess","0b1015",.15,.82)
	s.material("visor","354b51",.2,.17)
	s.materials.visor.clearcoat_enabled = true
	s.materials.visor.clearcoat = .8
	# Laminated glazing belongs to the same cool neutral palette as the shell.
	# Keep it dielectric and transparent; no opaque metallic mirror or refraction pass.
	s.materials.window.albedo_color=Color(.29,.37,.39,.30)
	s.materials.window.metallic=0.0
	s.materials.window.roughness=.14
	s.materials.window.metallic_specular=.55
	s.materials.window.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
	s.materials.window.cull_mode=BaseMaterial3D.CULL_DISABLED

static func mesh(s: Node3D, st: SurfaceTool, mat: String) -> MeshInstance3D:
	st.generate_tangents()
	var instance := MeshInstance3D.new()
	instance.mesh = st.commit()
	instance.material_override = s.materials[mat]
	s.add_child(instance)
	return instance

static func face(s: Node3D, points: Array, mat: String) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var normal: Vector3 = (points[1]-points[0]).cross(points[2]-points[0]).normalized()
	for i in range(1,points.size()-1):
		for j in [0,i+1,i]:
			st.set_normal(normal)
			st.set_uv(Vector2(points[j].x+points[j].z,points[j].y))
			st.add_vertex(points[j])
	var item := mesh(s,st,mat)
	var surface: StandardMaterial3D = s.materials[mat].duplicate()
	surface.cull_mode = BaseMaterial3D.CULL_DISABLED
	item.material_override = surface

static func prism(s: Node3D, outline: Array, thickness: float, mat: String) -> void:
	# A shaped armor plate, extruded in Y, not an axis-aligned box.
	var underside: Array = []
	for p in outline: underside.append(p-Vector3(0,thickness,0))
	face(s,outline,mat)
	var reverse := underside.duplicate()
	reverse.reverse()
	face(s,reverse,"dark")
	for i in outline.size():
		var j := (i+1)%outline.size()
		face(s,[outline[i],underside[i],underside[j],outline[j]],mat)

static func tube(s: Node3D, points: Array, radius: float, mat: String) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings: Array = []
	var normals: Array = []
	for j in points.size():
		var tangent: Vector3 = (points[mini(j+1,points.size()-1)]-points[maxi(0,j-1)]).normalized()
		var axis := Vector3.UP if absf(tangent.y)<.9 else Vector3.RIGHT
		var u := tangent.cross(axis).normalized()
		var v := tangent.cross(u).normalized()
		var ring: Array = []
		var norm: Array = []
		for i in 12:
			var n := u*cos(i*TAU/12)+v*sin(i*TAU/12)
			ring.append(points[j]+n*radius)
			norm.append(n)
		rings.append(ring)
		normals.append(norm)
	for j in range(points.size()-1):
		for i in 12:
			for c in [Vector2i(0,0),Vector2i(1,1),Vector2i(0,1),Vector2i(0,0),Vector2i(1,0),Vector2i(1,1)]:
				var a: int = j+c.x
				var b: int = (i+c.y)%12
				st.set_normal(normals[a][b])
				st.set_uv(Vector2(float(i+c.y)/12,float(a)*.25))
				st.add_vertex(rings[a][b])
	mesh(s,st,mat)

static func ellipsoid(s: Node3D, p: Vector3, size: Vector3, mat: String) -> MeshInstance3D:
	var sphere := SphereMesh.new()
	sphere.radius = .5
	sphere.height = 1
	sphere.radial_segments = 32
	sphere.rings = 16
	var m := MeshInstance3D.new()
	m.mesh = sphere
	m.material_override = s.materials[mat]
	m.position = p
	m.scale = size
	s.add_child(m)
	return m

static func transport_section(z: float, w: float, top: float, bottom: float, roof: float, chine: float) -> Array:
	return [Vector3(-w*.68,bottom,z),Vector3(w*.68,bottom,z),Vector3(w,bottom+.48,z),Vector3(w,chine,z),Vector3(roof,top,z),Vector3(-roof,top,z),Vector3(-w,chine,z),Vector3(-w,bottom+.48,z)]

static func body(s: Node3D) -> void:
	var collision_before:=s.get_children()
	# Primary volumes, not a decorated constant-width tube: command pod / neck / freight body.
	s.material("shell_backing","45575e",0,.73)
	var profile := [
		[-4.35,3.52,3.22,-.65,2.9551,2.62],
		[-1.11,3.65,3.32,-.65,2.88,2.6],
		[1.11,4.15,3.44,-.72,3.0,2.55],
		[2.8,5.15,3.58,-.85,3.15,2.05],
		[5.5,6.55,3.78,-1.0,3.35,1.25],
		[8.2,6.15,3.66,-1.0,3.35,1.25],
		[9.85,5.3,3.2,-.8,3.35,1.6],
		[11.1,3.2,2.5,-.45,2.4,1.2]]
	var rings: Array=[]
	for p in profile: rings.append(transport_section(p[0],p[1],p[2],p[3],p[4],p[5]))
	var form=preload("res://src/hull_form.gd").new()
	for j in range(rings.size()-1):
		for i in 8:
			if j==1 and i==2: continue # Real boarding opening.
			form.add([rings[j][i],rings[j][(i+1)%8],rings[j+1][(i+1)%8],rings[j+1][i]],"shell_backing",false,"chalk" if i in [3,5] else ("blue" if i==4 else "blue_dark"))
	# The aft bulkhead receives the same formed coating as the shell in armor.stern.
	# The pilot pod is genuinely narrower; only the sloping forward windshield is glazed.
	# The canopy shoulder runs directly into the pressure hull, without short collar rings.
	# Windshield vertices remain fixed; the long aft taper encloses the existing headliner.
	# The outer cheeks can stand clear of the pressure cabin: shorten the prow and widen
	# its shoulders without moving the central windshield or changing the interior layout.
	# Keep corresponding cheek/chamfer edges parallel, so the widened prow has planar folds.
	# A lower, narrower nose face turns the prow into a wedge under the fixed windscreen:
	# the deck drops ~29 degrees from the glazing sill and the pressed cap shrinks by a third.
	# Chamfer and bevel slopes copy the sill section (.65/1.002 and .48/.88) so every cheek stays planar.
	var bow: Array=transport_section(-10.65,1.50,.66,-.40,1.06,.66-(1.50-1.06)*.65/(2.75-1.748))
	bow[0]=Vector3(-1.06,-.40,-10.65);bow[1]=Vector3(1.06,-.40,-10.65)
	bow[2]=Vector3(1.50,-.40+(1.50-1.06)*.48/.88,-10.65)
	bow[7]=Vector3(-1.50,bow[2].y,-10.65)
	var cabin: Array=[bow,transport_section(-9.2,2.75,1.45,-.68,1.748,.80),transport_section(-7.9,3.0,2.55,-.68,1.938,1.90),rings.front()]
	var prow_planarity:=0.0
	for i in 8:
		var a: Vector3=bow[i];var b: Vector3=bow[(i+1)%8];var c: Vector3=cabin[1][(i+1)%8]
		prow_planarity=maxf(prow_planarity,absf((cabin[1][i]-a).dot((b-a).cross(c-a).normalized())))
	s.set_meta("prow_plane_error",prow_planarity)
	for j in range(cabin.size()-1):
		for i in 8:
			var mat := "window" if j==1 and i in [3,4,5] else ("hull" if i in [3,5] else "navy")
			form.add([cabin[j][i],cabin[j][(i+1)%8],cabin[j+1][(i+1)%8],cabin[j+1][i]],mat,mat=="window","chalk" if i in [3,5] else ("blue" if i==4 else "blue_dark"))
	var armor = HullSurface.new(s)
	armor.integrate()
	form.build(s,armor)
	armor.form=form
	armor.main_shell(rings)
	armor.cockpit(cabin)
	armor.bow_cap(cabin.front())
	armor.stern(rings.back())
	var shell_skin: Node3D=armor.finish();shell_skin.set_meta("hull_collision_role","shell")
	s.materials["drive_paint"] = armor.finishes.blue_dark
	s.materials["exterior_alloy"]=s.materials.trim.duplicate()
	s.materials.exterior_alloy.albedo_color=Color("687579")
	s.materials.exterior_alloy.metallic=.78
	s.materials.exterior_alloy.roughness=.58
	s.materials.exterior_alloy.normal_scale=.18
	s.materials["drive_steel"]=s.materials.exterior_alloy
	# Shoulder fairings continue the hull planes into the drive roots.
	var roots=HullSurface.new(s)
	roots.integrate()
	for side in [-1,1]:
		var sections: Array=[]
		# Start on the hull shoulder, bridge its taper, end on the nacelle crown.
		# Heights must lie outside both envelopes, not buried inside the old shell.
		for p in [[8.2,3.35,3.76,4.7,2.85,6.2,1.37],[9.4,3.35,3.42545,4.7,2.8,6.05,1.62],[10.5,2.856,2.936,4.7,2.62,5.95,1.76],[11.05,2.438,2.628,4.7,2.34,5.8,1.90]]:
			var row: Array=[]
			var a:=Vector3(side*p[1],p[2],p[0]);var c:=Vector3(side*p[5],p[6],p[0])
			var b:=Vector3(side*p[3],p[4],p[0])*2-(a+c)*.5
			for i in 7:
				var t:=float(i)/6
				row.append(a*(1-t)*(1-t)+b*2*t*(1-t)+c*t*t)
			sections.append(row)
		# Shared grid normals are limited to this formed fairing, not the flat armor panels.
		for j in range(sections.size()-1):
			for i in 6:
				var st: SurfaceTool=roots.stream("blue_dark" if i<4 else "chalk")
				var order: Array=[Vector2i(0,0),Vector2i(1,0),Vector2i(1,1),Vector2i(0,0),Vector2i(1,1),Vector2i(0,1)]
				if side>0: order.reverse()
				for c in order:
					var row: int=j+c.x;var col: int=i+c.y
					var dz: Vector3=sections[mini(row+1,sections.size()-1)][col]-sections[maxi(row-1,0)][col]
					var dx: Vector3=sections[row][mini(col+1,6)]-sections[row][maxi(col-1,0)]
					var n:=dz.cross(dx).normalized()
					if n.y<0: n=-n
					st.set_normal(n);st.set_color(Color(0,1,0,1))
					st.set_uv(Vector2(float(col)*.5,sections[row][col].z))
					st.add_vertex(sections[row][col])
		# Close the raised leading edge into the cargo shoulder, including its bevel.
		# The continuous cover previously had a thin open crescent at z=8.2.
		var leading_lower: Array=[]
		for p in sections.front():
			var x: float=minf(absf(p.x),5.85)
			var y: float=lerpf(3.66,1.25,clampf((x-3.35)/2.8,0,1))-.40
			leading_lower.append(Vector3(side*x,y,8.2))
		for i in 6:
			var q: Array=[sections.front()[i],sections.front()[i+1],leading_lower[i+1],leading_lower[i]]
			if side<0:q.reverse()
			roots.skin(q,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],0,"blue_dark" if i<4 else "chalk")
		var front_corner: Vector3=sections.front().back()
		var front_closure: Array=[front_corner,leading_lower.back(),front_corner-Vector3(0,.28,0)]
		if (front_closure[1]-front_closure[0]).cross(front_closure[2]-front_closure[0]).z>0:front_closure.reverse()
		roots.polygon(front_closure,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE],"chalk")
		# Two pressed folds turn the fairing into a thick capped lip, with no razor-like skirt.
		for i in 6:
			var a: Vector3=sections.back()[i];var b: Vector3=sections.back()[i+1]
			var coat: String="blue_dark" if i<4 else "chalk"
			for offsets in [[Vector3.ZERO,Vector3(0,-.09,.04)],[Vector3(0,-.09,.04),Vector3(0,-.22,-.10)]]:
				var q: Array=[a+offsets[0],b+offsets[0],b+offsets[1],a+offsets[1]]
				if side>0: q.reverse()
				roots.skin(q,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],0,coat)
		for j in range(sections.size()-1):
			var a: Vector3=sections[j].back();var b: Vector3=sections[j+1].back()
			var q: Array=[a,a-Vector3(0,.28,0),b-Vector3(0,.28,0),b]
			if side>0: q.reverse()
			roots.skin(q,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],0,"chalk")
			# Follow the tapered roof; return far enough to overlap its geometric edge bevel.
			# The former edge drifted outside the stern and left an unsupported floating wing.
			a=sections[j].front();b=sections[j+1].front()
			q=[a,b,b-Vector3(0,.36,0),a-Vector3(0,.36,0)]
			if side>0:q.reverse()
			roots.skin(q,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],0,"blue_dark")
		# Close the small corner where the trailing fold meets the outside return.
		var corner: Vector3=sections.back().back()
		var closure: Array=[corner,corner+Vector3(0,-.09,.04),corner+Vector3(0,-.22,-.10),corner-Vector3(0,.28,0)]
		if (closure[1]-closure[0]).cross(closure[2]-closure[0]).x*side<0:closure.reverse()
		roots.polygon(closure,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"chalk")
		corner=sections.back().front()
		closure=[corner,corner+Vector3(0,-.09,.04),corner+Vector3(0,-.22,-.10),corner-Vector3(0,.36,0)]
		if (closure[1]-closure[0]).cross(closure[2]-closure[0]).x*side>0:closure.reverse()
		roots.polygon(closure,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],"blue_dark")
		stern_cradle(roots,side)
	var fairing_skin: Node3D=roots.finish();fairing_skin.set_meta("hull_collision_role","fairing")
	var maneuver=HullSurface.new(s);maneuver.integrate()
	for side in [-1,1]:
		# The mullions are now surface-mapped onto the glazing in canopy_return.
		# Short, thick power pods are integrated into the wide stern.
		var before:=s.get_children()
		engine(s,side)
		var assembly:=Node3D.new()
		assembly.name="PortDrive" if side<0 else "StarboardDrive"
		s.add_child(assembly)
		for child in s.get_children():
			if child!=assembly and child is Node3D and not child in before: child.reparent(assembly)
		# Keep the intake buried in the shoulder while shortening the exposed drive barrel.
		assembly.scale=Vector3(1.3,1.3,.46)
		assembly.position=Vector3(side*(4.7-6.1*1.3),.0,7.9)
		for item in assembly.find_children("*","MeshInstance3D",true,false):
			if item.material_override is ShaderMaterial and item.material_override.get_shader_parameter("exterior_finish")==true:
				HullSurface.map_exterior_uv(item,s.global_transform.affine_inverse()*item.global_transform,Vector3(side*4.7,.78,0))
		# Maneuvering jets at the mass extremities, rather than small automobile-like lamps.
		maneuver.maneuver_bank(Vector3(side*2.88,.35,-8.6),Vector3(side,0,-.1923))
		maneuver.maneuver_bank(Vector3(side*6.55,.58,5.65),Vector3(side,0,.14815))
		var label: Label3D=s.sign_text("K–01 / FREIGHT",Vector3(side*6.57,1.10,5.0),19,Color("b5c5cc"),side*PI/2)
		label.pixel_size=.004
		s.box(Vector3(side*6.58,1.26,5.5),Vector3(.1,.07,.3),"red" if side<0 else "cyan",false)
	var jets: Node3D=maneuver.finish();jets.name="ManeuverBanks"
	# The continuous shell carries this transition; no protruding rubber hoop between sections.
	# The cargo shell's own crown defines the side profile; no continuous add-on spine.
	tube(s,[Vector3(-1.2,3.28,-2.4),Vector3(-1.2,3.85,-2.25),Vector3(-1.2,4.1,-2.1)],.025,"exterior_alloy")
	s.sign_text("KESTREL",Vector3(0,.14,-10.705),15,Color("a7b9be"),PI)
	# Deferred collection reads the final fixed remnants after the boarding-bay cut.
	var collision:=HullCollision.new();s.add_child(collision);collision.setup(s,collision_before)

static func stern_cradle(skin: RefCounted, side: int) -> void:
	# A closed load-bearing haunch joins the aft keel to the lower drive casing.
	# These are continuous structural planes, not stacked decorative armor plates.
	var rings: Array=[]
	for data in [
		[10.0,[[2.8,.4],[5.6,.4],[5.70,0],[4.9,-.42],[2.8,-.65]]],
		[10.6,[[2.6,.4],[5.75,.4],[5.85,-.05],[5.3,-.77],[2.5,-.58]]],
		[11.1,[[2.4,.45],[5.75,.4],[5.85,-.05],[5.2,-.72],[2.15,-.40]]],
		# Terminal ring is recessed 6% toward the drive axis, behind its faceted skin.
		[11.7,[[3.572,.4698],[5.546,.4228],[5.64,.122],[5.029,-.3292],[3.995,-.1412]]]]:
		var ring: Array=[]
		for xy in data[1]:ring.append(Vector3(side*xy[0],xy[1],data[0]))
		rings.append(ring)
	for j in range(rings.size()-1):
		for i in 5:
			var k: int=(i+1)%5
			var q: Array=[rings[j][i],rings[j][k],rings[j+1][k],rings[j+1][i]]
			if side>0:q.reverse()
			skin.skin(q,[Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.DOWN],0,"blue_dark" if i in [0,3,4] else "blue")
	for end in [0,rings.size()-1]:
		var q: Array=rings[end].duplicate()
		var desired:=Vector3.FORWARD if end==0 else Vector3.BACK
		if (q[1]-q[0]).cross(q[2]-q[0]).dot(desired)<0:q.reverse()
		var uv: Array=[]
		for p in q:uv.append(Vector2(p.x,p.y))
		skin.polygon(q,uv,"blue_dark")

static func engine(s: Node3D, side: int) -> void:
	var x := side*6.1
	# Rotational lathe with smooth normals; staged nacelle and real nozzle cavity.
	var profiles := [Vector3(2.65,.42,.6),Vector3(3.15,.85,.6),Vector3(3.65,1.02,.6),Vector3(6.5,1.04,.6),Vector3(8.65,.86,.6),Vector3(9.2,.72,.6)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in range(profiles.size()-1):
		for i in 48:
			for c in [Vector2i(0,0),Vector2i(1,1),Vector2i(0,1),Vector2i(0,0),Vector2i(1,0),Vector2i(1,1)]:
				var p: Vector3=profiles[j+c.x]
				var a: float=(i+c.y)*TAU/48
				var slope: float=(profiles[j+1].y-profiles[j].y)/(profiles[j+1].x-profiles[j].x)
				st.set_normal(Vector3(cos(a),sin(a),-slope).normalized())
				st.set_color(Color(0,1,0,1))
				st.set_uv(Vector2(float(i+c.y)/48,p.x*.2))
				st.add_vertex(Vector3(x+cos(a)*p.y,p.z+sin(a)*p.y,p.x))
	var barrel:=mesh(s,st,"drive_paint");barrel.set_meta("hull_collision_role","drive")
	for z in [8.7]: # Only the exposed hot-section collar needs an external metal ring.
		var radius := .87 if z>8 else .98
		s.Art.ring(s,Vector3(x,.6,z),radius,radius+.075,"drive_steel",Vector3(PI/2,0,0))
	var pod_armor = HullSurface.new(s)
	pod_armor.integrate()
	# A close-fitting twelve-sided cowl follows the round drive, with one narrow service joint.
	# Chord clearance stays outside the lathed core; the nozzle and service pipes stay exposed.
	for i in 12:
		var a := (float(i)+.01)*TAU/12
		var b := (float(i)+.99)*TAU/12
		for range_z in [Vector2(3.55,6.60),Vector2(6.62,8.18),Vector2(8.18,8.55)]:
			var za: float=range_z.x
			var zb: float=range_z.y
			var r := 1.10 if za<6.62 else lerpf(1.10,.96,(za-6.62)/(8.55-6.62))
			var end_r := 1.12 if za<6.5 else lerpf(1.10,.96,(zb-6.62)/(8.55-6.62))
			# Continue the shoulder paint over the drive; ochre is a narrow service collar.
			var coat: String="chalk" if side*cos((a+b)*.5)>.5 and sin((a+b)*.5)>0 else "blue_dark"
			if za>=8.18:coat="orange"
			pod_armor.plate([Vector3(x+cos(a)*r,.6+sin(a)*r,za),Vector3(x+cos(b)*r,.6+sin(b)*r,za),Vector3(x+cos(b)*end_r,.6+sin(b)*end_r,zb),Vector3(x+cos(a)*end_r,.6+sin(a)*end_r,zb)],Rect2(0,0,1,1),coat,.035,false)
	var cowl_skin: Node3D=pod_armor.finish();cowl_skin.set_meta("hull_collision_role","drive")
	var intake: MeshInstance3D=s.cylinder(Vector3(x,.6,2.65),.39,.05,"recess")
	intake.set_meta("hull_collision_role","drive")
	intake.rotation.x=PI/2
	s.Art.ring(s,Vector3(x,.6,2.61),.3,.43,"drive_steel",Vector3(PI/2,0,0))
	var bell := CylinderMesh.new()
	bell.top_radius=.48
	bell.bottom_radius=.82
	bell.height=.8
	bell.radial_segments=48
	bell.cap_top=false
	bell.cap_bottom=false
	var nozzle:=MeshInstance3D.new()
	nozzle.mesh=bell
	nozzle.material_override=s.materials.exterior_alloy
	nozzle.position=Vector3(x,.6,9.4)
	nozzle.rotation.x=PI/2
	nozzle.set_meta("hull_collision_role","drive")
	s.add_child(nozzle)
	s.Art.ring(s,Vector3(x,.6,9.8),.72,.84,"drive_steel",Vector3(PI/2,0,0))
	var core: MeshInstance3D=s.cylinder(Vector3(x,.6,9.05),.49,.02,"engine_core")
	core.rotation.x=PI/2
	s.exhausts.append(core)
	for i in 12:
		var a := i*TAU/12
		tube(s,[Vector3(x+cos(a)*.86,.6+sin(a)*.86,8.65),Vector3(x+cos(a)*.62,.6+sin(a)*.62,9.1),Vector3(x+cos(a)*.83,.6+sin(a)*.83,9.78)],.028,"dark")

static func bedding(s: Node3D) -> void:
	# Cloth surface rolls over both mattress edges; silhouette and folds are geometry.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	for j in 28:
		for i in 24:
			for c in [Vector2i(0,0),Vector2i(1,1),Vector2i(0,1),Vector2i(0,0),Vector2i(1,0),Vector2i(1,1)]:
				var u := float(i+c.x)/24
				var v := float(j+c.y)/28
				var x := lerpf(-.69,.69,u)
				var z := lerpf(-3.3,-1.67,v)
				var edge := smoothstep(.55,.69,absf(x))
				var fold := .018*sin(v*24+u*6)+.012*sin(u*22-v*8)
				st.set_uv(Vector2(u*1.4,v*1.7))
				st.add_vertex(Vector3(-2.4+x,.89-edge*.29+fold,z))
	st.generate_normals()
	var m:=mesh(s,st,"blanket")
	m.material_override=s.materials.blanket.duplicate()
	m.material_override.cull_mode=BaseMaterial3D.CULL_DISABLED
	var pillow := ellipsoid(s,Vector3(-2.4,.86,-1.32),Vector3(.86,.23,.48),"cushion")
	pillow.rotation.y=.08
	tube(s,[Vector3(-2.78,.87,-1.3),Vector3(-2.67,.87,-1.5),Vector3(-2.15,.87,-1.51),Vector3(-2.01,.87,-1.32),Vector3(-2.14,.87,-1.11),Vector3(-2.65,.87,-1.1),Vector3(-2.78,.87,-1.3)],.008,"stitch")

static func ceiling(s: Node3D, p: Vector3, warm: bool) -> void:
	var outline: Array=[]
	# A shallow tray seated 5 mm into the ceiling slab (underside y=2.90), not a 120 mm box
	# hanging below a gap. Two flush diffusers; the luminaire keeps its position and output.
	var top:=p+Vector3(0,.065,0)
	for v in [Vector2(-.5,-1),Vector2(.5,-1),Vector2(.8,-.7),Vector2(.8,.7),Vector2(.5,1),Vector2(-.5,1),Vector2(-.8,.7),Vector2(-.8,-.7)]: outline.append(top+Vector3(v.x,0,v.y))
	prism(s,outline,.045,"seal")
	for side in [-1,1]:
		s.box(top+Vector3(side*.62,-.051,0),Vector3(.055,.012,1.3),"warm_light" if warm else "cyan",false)
	s.Art.downlight(s,p-Vector3(0,.18,0),Color("ffe0b6") if warm else Color("c5dee5"),1.75,6.0)

static func interior(s: Node3D) -> void:
	# Floor service plates and warning stencils are flat, so collision routes stay unchanged.
	for z in [-.3,3.5,6.1,8.6]:
		s.box(Vector3(0,.026,z),Vector3(.78,.008,.48),"navy",false)
		for x in [-.31,.31]:
			for dz in [-.17,.17]: s.cylinder(Vector3(x,.033,z+dz),.016,.009,"trim")
	for z in [1.65,6.95]:
		for i in 6:
			var stripe: MeshInstance3D=s.box(Vector3(-.55+i*.22,.032,z),Vector3(.09,.006,.2),"ochre",false)
			stripe.rotation.y=-.45
	# Small-scale legends and hardware keep the large panels from reading as blank slabs.
	for z in [-3.2,-1.6,.0,3.2,6.4,8.0]:
		var legend: Label3D=s.sign_text("K01 / "+str(int((z+4)*10))+"\nACCESS PANEL\nLATCH BEFORE DEPARTURE",Vector3(-3.125,1.99,z+.35),13,Color("354447"),PI/2)
		legend.pixel_size=.003
		for dz in [-.56,.56]:
			s.box(Vector3(-3.12,.85,z+dz),Vector3(.025,.12,.065),"trim",false)
