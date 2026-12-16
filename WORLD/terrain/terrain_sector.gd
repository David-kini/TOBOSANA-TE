class_name TerrainSector
extends Node3D
## Un secteur de terrain indépendant : maillage + collision HeightMapShape3D.
## Construit à la demande à partir du générateur, détruit sans effet sur ses voisins.

var ix: int = 0
var iz: int = 0
var lod_level: int = 0
var has_collision: bool = false
var vertex_count: int = 0
var heightmap_bytes: int = 0
var build_ms: float = 0.0

var _mesh_instance: MeshInstance3D
var _body: StaticBody3D

static var _shared_material: StandardMaterial3D
static var _ground_material: ShaderMaterial
static var textured: bool = false  ## true : sol texturé (shader), false : couleurs de sommets (Android)
static var leger: bool = false     ## profil WEB : sol texturé léger (terrain_ground_leger.gdshader, 5 textures sans relief)

const TEX_DIR: String = "res://ASSETS/textures/terrain/"

## Oublie le matériau de sol partagé : chaque carte repart des textures par défaut (sinon, en enchaînant les cartes,
## une carte hérite des textures réglées par la précédente).
static func reset_material() -> void:
	_ground_material = null

static func get_material() -> Material:
	if textured:
		if _ground_material == null:
			_ground_material = ShaderMaterial.new()
			_ground_material.shader = load("res://WORLD/terrain/terrain_ground_leger.gdshader" if leger else "res://WORLD/terrain/terrain_ground.gdshader")
			for pair in [["tex_forest", "forest_ground_06"], ["tex_leaves", "dry_decay_leaves"], ["tex_mudleaves", "brown_mud_leaves_01"], ["tex_mud", "aerial_mud_1"], ["tex_dirt", "dirt_floor"]]:
				_ground_material.set_shader_parameter(pair[0], load(TEX_DIR + "%s/%s_Diffuse_1k.jpg" % [pair[1], pair[1]]))
				_ground_material.set_shader_parameter(pair[0] + "_n", load(TEX_DIR + "%s/%s_nor_gl_1k.jpg" % [pair[1], pair[1]]))
			var nt: NoiseTexture2D = NoiseTexture2D.new()
			nt.width = 512
			nt.height = 512
			nt.seamless = true
			nt.generate_mipmaps = true
			var fnl: FastNoiseLite = FastNoiseLite.new()
			fnl.frequency = 0.012
			fnl.fractal_octaves = 4
			nt.noise = fnl
			_ground_material.set_shader_parameter("tex_noise", nt)
		return _ground_material
	if _shared_material == null:
		_shared_material = StandardMaterial3D.new()
		_shared_material.vertex_color_use_as_albedo = true
		_shared_material.roughness = 0.95
	return _shared_material

## cells = nombre de cases par côté du secteur (le secteur a cells+1 sommets par côté).
func build(gen: TerrainGenerator, sx: int, sz: int, cells: int, with_collision: bool, lod: int, collision_cells: int = 0) -> void:
	var t0: int = Time.get_ticks_usec()
	ix = sx
	iz = sz
	lod_level = lod
	var size: float = gen.params.sector_size_m()
	var x0: float = gen.params.origin.x + float(sx) * size
	var z0: float = gen.params.origin.y + float(sz) * size
	var step: float = size / float(cells)
	var n: int = cells + 1
	var verts: PackedVector3Array = PackedVector3Array()
	var normals: PackedVector3Array = PackedVector3Array()
	var colors: PackedColorArray = PackedColorArray()
	var heights: PackedFloat32Array = PackedFloat32Array()
	verts.resize(n * n)
	normals.resize(n * n)
	colors.resize(n * n)
	heights.resize(n * n)
	for j in n:
		for i in n:
			var wx: float = x0 + float(i) * step
			var wz: float = z0 + float(j) * step
			var h: float = gen.height_at(wx, wz)
			var nm: Vector3 = gen.normal_at(wx, wz)
			var k: int = j * n + i
			verts[k] = Vector3(wx, h, wz)
			normals[k] = nm
			colors[k] = gen.material_weights(wx, wz, h, nm)
			heights[k] = h
	var indices: PackedInt32Array = PackedInt32Array()
	indices.resize(cells * cells * 6)
	var w: int = 0
	for j in cells:
		for i in cells:
			var a: int = j * n + i
			var b: int = a + 1
			var c: int = a + n
			var d: int = c + 1
			indices[w] = a; indices[w + 1] = b; indices[w + 2] = c
			indices[w + 3] = b; indices[w + 4] = d; indices[w + 5] = c
			w += 6
	# Jupes : bande verticale sous chaque bord pour masquer les fissures entre secteurs de LOD différents.
	var skirt_depth: float = 10.0
	var base: int = n * n
	var skirt_idx: Array = []  # indices des sommets de bord, par arête, dans l'ordre de parcours
	skirt_idx.append(range(0, n).map(func(i: int) -> int: return i))                  # z = min
	skirt_idx.append(range(0, n).map(func(i: int) -> int: return (n - 1) * n + i))    # z = max
	skirt_idx.append(range(0, n).map(func(j: int) -> int: return j * n))              # x = min
	skirt_idx.append(range(0, n).map(func(j: int) -> int: return j * n + (n - 1)))    # x = max
	var flips: Array = [false, true, false, true]
	var extra_v: PackedVector3Array = PackedVector3Array()
	var extra_n: PackedVector3Array = PackedVector3Array()
	var extra_i: PackedInt32Array = PackedInt32Array()
	for e in 4:
		var edge: Array = skirt_idx[e]
		var first: int = base + extra_v.size()
		for k in n:
			var src: int = edge[k]
			extra_v.append(verts[src] - Vector3(0.0, skirt_depth, 0.0))
			extra_n.append(normals[src])
		for k in n - 1:
			var a: int = edge[k]
			var b: int = edge[k + 1]
			var a2: int = first + k
			var b2: int = first + k + 1
			if flips[e]:
				extra_i.append_array(PackedInt32Array([a, b, a2, b, b2, a2]))
			else:
				extra_i.append_array(PackedInt32Array([a, a2, b, b, a2, b2]))
	verts.append_array(extra_v)
	normals.append_array(extra_n)
	indices.append_array(extra_i)
	# Couleur d'albedo mélangée à partir des poids (prototype, avant textures PBR).
	var albedo: PackedColorArray = PackedColorArray()
	albedo.resize(verts.size())
	for k in verts.size():
		var wgt: Color = colors[k] if k < n * n else colors[_edge_source(k - n * n, n, skirt_idx)]
		albedo[k] = Color(0.55, 0.22, 0.12) * wgt.r + Color(0.36, 0.26, 0.17) * wgt.g + Color(0.22, 0.40, 0.14) * wgt.b + Color(0.42, 0.40, 0.38) * wgt.a
		albedo[k].a = 1.0
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	if textured:
		var wext: PackedColorArray = PackedColorArray()
		wext.resize(verts.size())
		for k in verts.size():
			wext[k] = colors[k] if k < n * n else colors[_edge_source(k - n * n, n, skirt_idx)]
		arrays[Mesh.ARRAY_COLOR] = wext
		# tangentes pour les normal maps projetées en XZ monde : T = +X projeté sur la surface, binormale = +Z
		var tang: PackedFloat32Array = PackedFloat32Array()
		tang.resize(verts.size() * 4)
		for k in verts.size():
			var nn: Vector3 = normals[k]
			var t: Vector3 = (Vector3.RIGHT - nn * nn.x).normalized()
			tang[k * 4] = t.x
			tang[k * 4 + 1] = t.y
			tang[k * 4 + 2] = t.z
			tang[k * 4 + 3] = -1.0
		arrays[Mesh.ARRAY_TANGENT] = tang
	else:
		arrays[Mesh.ARRAY_COLOR] = albedo
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, get_material())
	_mesh_instance = MeshInstance3D.new()
	_mesh_instance.mesh = mesh
	_mesh_instance.name = "Mesh"
	add_child(_mesh_instance)
	vertex_count = n * n
	heightmap_bytes = n * n * 4
	has_collision = with_collision
	if with_collision:
		_body = StaticBody3D.new()
		_body.name = "Collision"
		var cc: int = cells if collision_cells <= 0 else collision_cells
		var cn: int = cc + 1
		var cheights: PackedFloat32Array = heights
		if cc != cells:
			cheights = PackedFloat32Array()
			cheights.resize(cn * cn)
			var cstep: float = size / float(cc)
			for j in cn:
				for i in cn:
					cheights[j * cn + i] = gen.height_at(x0 + float(i) * cstep, z0 + float(j) * cstep)
		step = size / float(cc)
		var shape: HeightMapShape3D = HeightMapShape3D.new()
		shape.map_width = cn
		shape.map_depth = cn
		shape.map_data = cheights
		var cs: CollisionShape3D = CollisionShape3D.new()
		cs.shape = shape
		# La forme est centrée et d'unité 1 m par case : on met à l'échelle sur X/Z.
		cs.scale = Vector3(step, 1.0, step)
		cs.position = Vector3(x0 + size * 0.5, 0.0, z0 + size * 0.5)
		_body.add_child(cs)
		add_child(_body)
	name = "Sector_%d_%d" % [sx, sz]
	build_ms = float(Time.get_ticks_usec() - t0) / 1000.0

func _edge_source(extra_k: int, n: int, skirt_idx: Array) -> int:
	return (skirt_idx[extra_k / n] as Array)[extra_k % n]

func sector_rect(params: TerrainParams) -> Rect2:
	var size: float = params.sector_size_m()
	return Rect2(params.origin + Vector2(float(ix), float(iz)) * size, Vector2(size, size))
