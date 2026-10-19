extends RefCounted
## Reuses existing wall skins: metric UVs follow each wall, including oblique faces.
## Sealant, maintenance repaint and flush access covers do not add silhouette geometry.
const SURFACE = """
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
uniform vec4 tint : source_color;
uniform sampler2D detail_map : filter_linear_mipmap_anisotropic, repeat_enable;
instance uniform vec2 panel_span = vec2(8.0,10.0);
instance uniform float panel_seed = 0.0;
instance uniform float maintenance_enabled = 1.0;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.0-2.0*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float rect(vec2 p,vec2 half_size){vec2 d=abs(p)-half_size;return length(max(d,vec2(0.0)))+min(max(d.x,d.y),0.0);}
void fragment(){
 vec2 p=UV;
 float aa=max(length(fwidth(p)),.0015);
 float seed=panel_seed;
 float variation=h(vec2(seed,3.4));
 float micro=texture(detail_map,p*2.8).r;
 float edge=min(min(p.x,p.y),min(panel_span.x-p.x,panel_span.y-p.y));
 float seam=1.0-smoothstep(.016-aa,.016+aa,edge);
 float deposit=(1.0-smoothstep(.03,.25,edge))*(.30+.70*n(p*vec2(2.6,1.1)+seed));
 float faded=n(p*.45+seed);
 ALBEDO=tint.rgb*(.92+.14*variation+.035*(faded-.5));
 ROUGHNESS=clamp(.72+(micro-.5)*.08+(variation-.5)*.06,.60,.86);
 METALLIC=0.0;SPECULAR=.30;
 ALBEDO*=1.0-deposit*.17;
 ALBEDO=mix(ALBEDO,vec3(.035,.042,.038),seam*.75);
 ROUGHNESS=mix(ROUGHNESS,.88,seam);
 // A limited repaired coating patch, with a centimetre-scale uneven roller boundary.
 vec2 repair_size=min(vec2(1.6+1.4*h(vec2(seed,5.1)),.6+.9*h(vec2(seed,5.2))),panel_span*vec2(.30,.22));
 // Patch sits near a panel edge, not in a repeated row of fake windows.
 float side=step(.5,h(vec2(seed,5.3)));
 vec2 repair_center=vec2(mix(.18+repair_size.x*.5,panel_span.x-.18-repair_size.x*.5,side),panel_span.y*(.24+.47*h(vec2(seed,5.0))));
 float boundary=rect(p-repair_center,repair_size*.5)+.09*(n(p*3.0+seed)-.5);
 float repaired=(1.0-smoothstep(-aa-.015,aa+.015,boundary))*step(.58,h(vec2(seed,4.7)))*maintenance_enabled;
 ALBEDO=mix(ALBEDO,tint.rgb*vec3(1.04,1.025,1.0),repaired*.8);
 ROUGHNESS=mix(ROUGHNESS,.70,repaired);
 // Flush inspection cover, selectively placed; no extra protruding boxes or windows.
 float service=step(.72,h(vec2(seed,8.2)))*maintenance_enabled;
 vec2 c=panel_span*vec2(.73,.37);
 vec2 cover_size=min(vec2(.92,.72),panel_span*vec2(.21,.20));
 float cover_edge=rect(p-c,cover_size*.5);
 float cover=(1.0-smoothstep(-aa,aa,cover_edge))*service;
 float gasket=(1.0-smoothstep(.009-aa,.009+aa,abs(cover_edge)))*service;
 ALBEDO=mix(ALBEDO,tint.rgb*.87,cover*.75);
 ALBEDO=mix(ALBEDO,vec3(.045,.052,.048),gasket*.75);
 // Tool polish around the cover perimeter, interrupted rather than a perfect bright outline.
 float rub=(1.0-smoothstep(.015,.065,abs(cover_edge)))*smoothstep(.52,.80,n(p*vec2(8.0,3.0)+seed))*service;
 ALBEDO=mix(ALBEDO,vec3(.30,.32,.30),rub*.22);
 ROUGHNESS=mix(ROUGHNESS,.53,rub*.45);
 // Four recessed fasteners, anti-aliased in metres; two small inspection witness strokes.
 vec2 fastener=abs(p-c)-(cover_size*.5-vec2(.065));
 float bolt=(1.0-smoothstep(.018-aa,.018+aa,length(fastener)))*service;
 ALBEDO=mix(ALBEDO,vec3(.11,.12,.115),bolt);
 vec2 witness=p-c-vec2(cover_size.x*.5-.08,cover_size.y*.5+.055);
 float mark=(1.0-smoothstep(-aa,aa,rect(witness,vec2(.095,.018))))*service;
 ALBEDO=mix(ALBEDO,vec3(.48,.37,.17),mark*.8);
 // Sparse seam abrasions reveal primer, not uniform rust or rain streaks in vacuum.
 float abrasion=(1.0-smoothstep(.022,.065,edge))*smoothstep(.73,.91,n(p*vec2(22.0,35.0)+seed));
 ALBEDO=mix(ALBEDO,vec3(.29,.30,.27),abrasion*.36);
 ROUGHNESS=mix(ROUGHNESS,.55,abrasion*.5);
}
"""

static func palette(ship: Node3D) -> void:
	var shader:=Shader.new()
	shader.code=SURFACE.replace("instance uniform","uniform") if RenderingServer.get_current_rendering_method()=="gl_compatibility" else SURFACE
	for entry in [["wall_slate","60675f"],["wall_ivory","999b8f"]]:
		var material:=ShaderMaterial.new();material.shader=shader
		material.set_shader_parameter("tint",Color(entry[1]))
		material.set_shader_parameter("detail_map",ship.materials.navy.roughness_texture)
		ship.materials[entry[0]]=material

static func skin(factory: RefCounted,p: Vector3,q: Vector3,low: float,high: float,key: String,inside: Vector3,seed: float,occupied: bool) -> void:
	var span:=Vector2(p.distance_to(q),high-low)
	var vertices: Array[Vector3]=[p+Vector3.UP*low,q+Vector3.UP*low,q+Vector3.UP*high,p+Vector3.UP*high]
	var coords: Array[Vector2]=[Vector2.ZERO,Vector2(span.x,0),span,Vector2(0,span.y)]
	var normal: Vector3=(q-p).cross(Vector3.UP).normalized()
	var indices: Array=[0,2,1,0,3,2]
	if normal.dot((vertices[0]+vertices[2])*.5-inside)<0:
		normal=-normal;indices=[0,1,2,0,2,3]
	var st:=SurfaceTool.new();st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in indices:
		st.set_normal(normal);st.set_uv(coords[i]);st.add_vertex(vertices[i])
	st.generate_tangents()
	var m: MeshInstance3D=factory.mesh(st.commit(),Vector3.ZERO,"wall_ivory" if key=="station_ivory" else "wall_slate")
	m.set_meta("station_wall",true);m.set_meta("wall_span",span)
	if RenderingServer.get_current_rendering_method()=="gl_compatibility":
		m.material_override=m.material_override.duplicate()
		m.material_override.set_shader_parameter("panel_span",span)
		m.material_override.set_shader_parameter("panel_seed",seed)
		m.material_override.set_shader_parameter("maintenance_enabled",0.0 if occupied else 1.0)
	else:
		m.set_instance_shader_parameter("panel_span",span)
		m.set_instance_shader_parameter("panel_seed",seed)
		m.set_instance_shader_parameter("maintenance_enabled",0.0 if occupied else 1.0)
