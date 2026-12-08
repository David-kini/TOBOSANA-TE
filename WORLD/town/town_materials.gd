class_name TownMaterials
extends RefCounted
## Matériaux partagés (textures Poly Haven CC0, projection triplanaire en coordonnées monde : pas d'UV à calculer).

const TEX: String = "res://ASSETS/textures/town/"  
static var _cache: Dictionary = {}

static func tri(tex: String, scale_m: float, tint: Color = Color.WHITE, rough: float = 0.9) -> StandardMaterial3D:
	var key: String = "%s|%.2f|%s" % [tex, scale_m, tint.to_html()]
	if _cache.has(key):
		return _cache[key]
	var m: StandardMaterial3D = StandardMaterial3D.new()
	var d: Texture2D = load(TEX + "%s/%s_Diffuse_1k.jpg" % [tex, tex])
	if d != null:
		m.albedo_texture = d
		var n: Texture2D = load(TEX + "%s/%s_nor_gl_1k.jpg" % [tex, tex])
		if n != null:
			m.normal_enabled = true
			m.normal_texture = n
	m.albedo_color = tint
	m.roughness = rough
	m.uv1_triplanar = true
	m.uv1_world_triplanar = true
	m.uv1_scale = Vector3.ONE / scale_m
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	_cache[key] = m
	return m

static func flat(c: Color, rough: float = 0.8, metal: float = 0.0) -> StandardMaterial3D:
	var key: String = "flat|%s|%.2f|%.2f" % [c.to_html(), rough, metal]
	if _cache.has(key):
		return _cache[key]
	var m: StandardMaterial3D = StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.metallic = metal
	_cache[key] = m
	return m

static var batching: bool = false
static var _batch: Dictionary = {}   ## Material -> Array[Transform3D] (cube unité mis à l'échelle)
static var _unit: BoxMesh = null

## Regroupe toutes les boîtes ajoutées depuis begin_batch() en un MultiMesh par matériau (peu d'appels de dessin).
static func begin_batch() -> void:
	batching = true
	_batch = {}

static func end_batch(parent: Node3D, vis_end: float = 0.0) -> int:
	batching = false
	if _unit == null:
		_unit = BoxMesh.new()
	var n: int = 0
	for m in _batch:
		var arr: Array = _batch[m]
		var mm: MultiMesh = MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = _unit
		mm.instance_count = arr.size()
		for i in arr.size():
			mm.set_instance_transform(i, arr[i])
		var mi: MultiMeshInstance3D = MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = m
		if vis_end > 0.0:
			mi.visibility_range_end = vis_end
		parent.add_child(mi)
		n += arr.size()
	_batch = {}
	return n

## Ajoute une boîte (maillage + collision facultative) à un parent.
static func box(parent: Node3D, size: Vector3, xf: Transform3D, mat: Material, collide: bool = true) -> MeshInstance3D:
	if collide:
		var sb0: StaticBody3D = StaticBody3D.new()
		var cs0: CollisionShape3D = CollisionShape3D.new()
		var sh0: BoxShape3D = BoxShape3D.new()
		sh0.size = size
		cs0.shape = sh0
		sb0.add_child(cs0)
		sb0.transform = xf
		parent.add_child(sb0)
	if batching:
		if not _batch.has(mat):
			_batch[mat] = []
		(_batch[mat] as Array).append(Transform3D(xf.basis * Basis.from_scale(size), xf.origin))
		return null
	var mi: MeshInstance3D = MeshInstance3D.new()
	var bm: BoxMesh = BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.transform = xf
	parent.add_child(mi)
	return mi
