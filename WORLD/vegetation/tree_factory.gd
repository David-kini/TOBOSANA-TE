class_name TreeFactory
extends RefCounted
## Génère des arbres tropicaux procéduraux (tronc effilé, branches, houppiers en blobs) en ArrayMesh à couleurs de sommets.
## 3 espèces x N variantes, 2 niveaux de détail. Reproductible par graine. Aucune ressource importée.

enum Species { GRAND, MOYEN, JEUNE }

var _verts: PackedVector3Array = PackedVector3Array()
var _norms: PackedVector3Array = PackedVector3Array()
var _cols: PackedColorArray = PackedColorArray()
var _idx: PackedInt32Array = PackedInt32Array()
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()
var _noise: FastNoiseLite = FastNoiseLite.new()

static var _material: StandardMaterial3D

static func get_material() -> StandardMaterial3D:
	if _material == null:
		_material = StandardMaterial3D.new()
		_material.vertex_color_use_as_albedo = true
		_material.roughness = 0.95
		_material.cull_mode = BaseMaterial3D.CULL_BACK
	return _material

static var _cache: Dictionary = {}

## Maillages mis en cache : un même arbre n'est construit qu'une fois (important pour le streaming par cellules).
static func make(species: int, variant: int, lod: int) -> ArrayMesh:
	var ck: String = "%d/%d/%d" % [species, variant, lod]
	if _cache.has(ck):
		return _cache[ck]
	var m: ArrayMesh = _make_uncached(species, variant, lod)
	_cache[ck] = m
	return m

static func _make_uncached(species: int, variant: int, lod: int) -> ArrayMesh:
	var f: TreeFactory = TreeFactory.new()
	return f._build(species, variant, lod)

func _build(species: int, variant: int, lod: int) -> ArrayMesh:
	_rng.seed = 1000 * (species + 1) + variant * 17 + 3
	_noise.seed = _rng.seed
	_noise.frequency = 0.9
	var h: float
	var r0: float
	var branches: int
	var blob_r: float
	var reach: float
	match species:
		Species.GRAND:
			h = _rng.randf_range(18.0, 24.0)
			r0 = _rng.randf_range(0.4, 0.55)
			branches = 5
			blob_r = _rng.randf_range(3.6, 4.6)
			reach = 6.0
		Species.MOYEN:
			h = _rng.randf_range(11.0, 14.0)
			r0 = _rng.randf_range(0.22, 0.3)
			branches = 4
			blob_r = _rng.randf_range(2.6, 3.2)
			reach = 3.6
		_:
			h = _rng.randf_range(6.0, 8.0)
			r0 = _rng.randf_range(0.1, 0.14)
			branches = 3
			blob_r = _rng.randf_range(1.5, 1.9)
			reach = 2.0
	var bark: Color = Color(0.27, 0.19, 0.12)
	var lean: Vector3 = Vector3(_rng.randf_range(-0.04, 0.04), 0.0, _rng.randf_range(-0.04, 0.04))
	var sides: int = 8 if lod == 0 else 5
	# Tronc : 3 tronçons légèrement courbés, base évasée.
	var segs: int = 3 if lod == 0 else 1
	var prev: Vector3 = Vector3.ZERO
	var pr: float = r0 * 1.35
	for s in range(1, segs + 1):
		var t: float = float(s) / float(segs)
		var p: Vector3 = Vector3(lean.x * h * t * t, h * 0.78 * t, lean.z * h * t * t)
		var r: float = lerpf(r0 * 1.35, r0 * 0.45, t)
		_tube(prev, p, pr, r, sides, bark.darkened(0.1 * t))
		prev = p
		pr = r
	var top: Vector3 = prev
	var leaf_hi: Color = Color(0.22, 0.42, 0.12)
	var leaf_lo: Color = Color(0.1, 0.27, 0.09)
	if lod == 0:
		for b in branches:
			var ang: float = TAU * (float(b) + _rng.randf_range(-0.25, 0.25)) / float(branches)
			var dir: Vector3 = Vector3(cos(ang), _rng.randf_range(0.45, 0.8), sin(ang)).normalized()
			var start: Vector3 = top * _rng.randf_range(0.7, 0.95)
			var end: Vector3 = start + dir * reach * _rng.randf_range(0.8, 1.2)
			_tube(start, end, r0 * 0.38, r0 * 0.12, 5, bark)
			_blob((start + end) * 0.5 + Vector3(0, blob_r * 0.35, 0), blob_r * 0.75, 0.62, 1, leaf_lo.lerp(leaf_hi, _rng.randf()))
			_blob(end + Vector3(0, blob_r * 0.25, 0), blob_r * 0.9, 0.62, 1, leaf_lo.lerp(leaf_hi, _rng.randf()))
		_blob(top + Vector3(0, blob_r * 0.5, 0), blob_r, 0.7, 1, leaf_hi)
	else:
		_blob(top + Vector3(0, blob_r * 0.5, 0), blob_r * 1.5, 0.65, 0, leaf_lo.lerp(leaf_hi, 0.6))
		_blob(top + Vector3(blob_r * 0.7, blob_r * 0.1, 0), blob_r * 1.0, 0.65, 0, leaf_lo)
		_blob(top + Vector3(-blob_r * 0.7, blob_r * 0.1, blob_r * 0.4), blob_r * 1.0, 0.65, 0, leaf_lo)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _verts
	arrays[Mesh.ARRAY_NORMAL] = _norms
	arrays[Mesh.ARRAY_COLOR] = _cols
	arrays[Mesh.ARRAY_INDEX] = _idx
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, get_material())
	return mesh

func triangle_count() -> int:
	return _idx.size() / 3

## Cylindre effilé entre a et b.
func _tube(a: Vector3, b: Vector3, ra: float, rb: float, sides: int, col: Color) -> void:
	var axis: Vector3 = (b - a).normalized()
	var ref: Vector3 = Vector3.UP if absf(axis.y) < 0.95 else Vector3.RIGHT
	var u: Vector3 = axis.cross(ref).normalized()
	var v: Vector3 = axis.cross(u).normalized()
	var base: int = _verts.size()
	for i in sides:
		var ang: float = TAU * float(i) / float(sides)
		var n: Vector3 = u * cos(ang) + v * sin(ang)
		_verts.append(a + n * ra)
		_norms.append(n)
		_cols.append(col)
		_verts.append(b + n * rb)
		_norms.append(n)
		_cols.append(col)
	for i in sides:
		var i0: int = base + i * 2
		var i1: int = base + ((i + 1) % sides) * 2
		_idx.append_array(PackedInt32Array([i0, i0 + 1, i1, i1, i0 + 1, i1 + 1]))

## Blob feuillu : icosphère déformée par du bruit, écrasée verticalement.
func _blob(center: Vector3, radius: float, squash: float, subdiv: int, col: Color) -> void:
	var t: float = (1.0 + sqrt(5.0)) * 0.5
	var pts: Array[Vector3] = [
		Vector3(-1, t, 0), Vector3(1, t, 0), Vector3(-1, -t, 0), Vector3(1, -t, 0),
		Vector3(0, -1, t), Vector3(0, 1, t), Vector3(0, -1, -t), Vector3(0, 1, -t),
		Vector3(t, 0, -1), Vector3(t, 0, 1), Vector3(-t, 0, -1), Vector3(-t, 0, 1)]
	for i in pts.size():
		pts[i] = pts[i].normalized()
	var faces: Array = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
		[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
	for _s in subdiv:
		var cache: Dictionary = {}
		var nf: Array = []
		for f in faces:
			var m: Array[int] = []
			for k in 3:
				var a: int = f[k]
				var b: int = f[(k + 1) % 3]
				var key: int = mini(a, b) * 100000 + maxi(a, b)
				if not cache.has(key):
					pts.append(((pts[a] + pts[b]) * 0.5).normalized())
					cache[key] = pts.size() - 1
				m.append(cache[key])
			nf.append([f[0], m[0], m[2]])
			nf.append([f[1], m[1], m[0]])
			nf.append([f[2], m[2], m[1]])
			nf.append([m[0], m[1], m[2]])
		faces = nf
	var base: int = _verts.size()
	for p in pts:
		var n: float = _noise.get_noise_3d(p.x * 2.0 + center.x, p.y * 2.0 + center.y, p.z * 2.0 + center.z)
		var rr: float = radius * (1.0 + n * 0.28)
		var pos: Vector3 = center + Vector3(p.x * rr, p.y * rr * squash, p.z * rr)
		_verts.append(pos)
		_norms.append(Vector3(p.x, p.y / maxf(squash, 0.1), p.z).normalized())
		var shade: float = clampf(0.75 + p.y * 0.35 + n * 0.25, 0.4, 1.3)
		_cols.append(Color(col.r * shade, col.g * shade, col.b * shade, 1.0))
	for f in faces:
		_idx.append_array(PackedInt32Array([base + f[0], base + f[1], base + f[2]]))

## Branche tombée au sol : tronçon effilé couché avec une fourche. Origine au sol.
static func make_fallen_branch(variant: int) -> ArrayMesh:
	var f: TreeFactory = TreeFactory.new()
	f._rng.seed = 5000 + variant
	var len: float = f._rng.randf_range(1.6, 3.4)
	var r: float = f._rng.randf_range(0.04, 0.09)
	var bark: Color = Color(0.10, 0.07, 0.04).lerp(Color(0.20, 0.14, 0.08), f._rng.randf())
	f._tube(Vector3(0, r, 0), Vector3(len, r * 1.2, f._rng.randf_range(-0.2, 0.2)), r, r * 0.35, 5, bark)
	var fork_at: float = f._rng.randf_range(0.3, 0.6) * len
	f._tube(Vector3(fork_at, r * 1.1, 0), Vector3(fork_at + len * 0.35, r * 1.5, f._rng.randf_range(0.4, 0.9)), r * 0.55, r * 0.18, 4, bark)
	if variant % 2 == 0:
		f._tube(Vector3(len * 0.7, r, 0), Vector3(len * 0.95, r * 1.3, -f._rng.randf_range(0.3, 0.6)), r * 0.4, r * 0.12, 4, bark)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = f._verts
	arrays[Mesh.ARRAY_NORMAL] = f._norms
	arrays[Mesh.ARRAY_COLOR] = f._cols
	arrays[Mesh.ARRAY_INDEX] = f._idx
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	mesh.surface_set_material(0, get_material())
	return mesh
