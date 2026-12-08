class_name RiverWater
extends MeshInstance3D
## Surface de la rivière : ruban qui suit la ligne de la rivière au niveau de l'eau.

func build(river: RiverSpec, extra_width: float = 5.0) -> void:
	var st: SurfaceTool = SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var step: float = 6.0
	var n: int = int(ceil(river.total_length / step))
	var hw: float = river.width * 0.5 + extra_width * 0.5
	var rows: Array = []
	for i in n + 1:
		var s: float = minf(float(i) * step, river.total_length)
		var p: Vector2 = river.point_at(s)
		var a: Vector2 = river.point_at(s - 3.0)
		var b: Vector2 = river.point_at(s + 3.0)
		var dir: Vector2 = (b - a).normalized()
		var nrm: Vector2 = Vector2(-dir.y, dir.x)
		var y: float = river.level_at_s(s)
		rows.append([Vector3(p.x + nrm.x * hw, y, p.y + nrm.y * hw), Vector3(p.x - nrm.x * hw, y, p.y - nrm.y * hw), s])
	for i in n:
		var r0: Array = rows[i]
		var r1: Array = rows[i + 1]
		var v: Array = [r0[0], r0[1], r1[0], r1[1]]
		var uv: Array = [Vector2(0, r0[2] * 0.08), Vector2(1, r0[2] * 0.08), Vector2(0, r1[2] * 0.08), Vector2(1, r1[2] * 0.08)]
		for idx in [0, 2, 1, 1, 2, 3]:
			st.set_uv(uv[idx])
			st.set_normal(Vector3.UP)
			st.add_vertex(v[idx])
	mesh = st.commit()
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = Color(0.16, 0.27, 0.22, 0.82)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.roughness = 0.06
	m.metallic = 0.25
	m.metallic_specular = 0.9
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	name = "Eau"
