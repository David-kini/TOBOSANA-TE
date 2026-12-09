class_name RiverSpec
extends RefCounted
## Rivière définie par une ligne brisée : le terrain est creusé en berge puis en lit, le niveau de l'eau suit le relief (pente limitée).

const STEP: float = 8.0
var points: PackedVector2Array = PackedVector2Array()
var width: float = 14.0
var depth: float = 2.5
var bank: float = 10.0
var total_length: float = 0.0
var _cum: PackedFloat32Array = PackedFloat32Array()
var _lv: PackedFloat32Array = PackedFloat32Array()
var _gen: TerrainGenerator
## Finition (0 = rivière régulière, comme dans Mabila) : largeur et berges qui varient d'une rive à l'autre.
var irregular: float = 0.0
## Rapides : intervalles [s_début, s_fin] en mètres le long de la rivière. L'eau y descend plus vite et le lit est peu profond.
var rapids: Array[Vector2] = []
var rapids_drop: float = 1.6  ## dénivelé de chaque rapide (m)
var _noise: FastNoiseLite
## Tronçon [s_début, s_fin] où la rivière reste régulière (sous un pont, par exemple).
var calm: Vector2 = Vector2(-1.0, -1.0)

func _calm_k(s: float) -> float:
	if calm.y < 0.0:
		return 1.0
	return 1.0 - smoothstep(calm.x - 30.0, calm.x, s) * (1.0 - smoothstep(calm.y, calm.y + 30.0, s))

func set_points(p: PackedVector2Array) -> void:
	points = p
	_cum = PackedFloat32Array()
	_cum.append(0.0)
	for i in range(1, points.size()):
		_cum.append(_cum[i - 1] + points[i - 1].distance_to(points[i]))
	total_length = _cum[_cum.size() - 1]

func attach(gen: TerrainGenerator) -> void:
	_gen = gen
	_lv = PackedFloat32Array()

func _n(v: float, seed_off: float) -> float:
	if _noise == null:
		_noise = FastNoiseLite.new()
		_noise.seed = 77
		_noise.frequency = 1.0
		_noise.fractal_octaves = 3
	return _noise.get_noise_2d(v, seed_off)

## Côté de la rive (-1 ou 1) du point (x, z) par rapport à l'axe à l'abscisse s.
func side_of(x: float, z: float, s: float) -> float:
	var a: Vector2 = point_at(s - 2.0)
	var b: Vector2 = point_at(s + 2.0)
	var t: Vector2 = b - a
	var q: Vector2 = Vector2(x, z) - point_at(s)
	return 1.0 if t.x * q.y - t.y * q.x >= 0.0 else -1.0

## Demi-largeur de l'eau sur une rive : varie lentement le long de la rivière, différemment sur chaque rive.
func half_width_at(s: float, side: float) -> float:
	var hw: float = width * 0.5
	if irregular <= 0.0:
		return hw
	var v: float = _n(s * 0.018, 11.0 + side * 40.0) * 0.75 + _n(s * 0.07, 3.0 + side * 40.0) * 0.25
	return hw * (1.0 + irregular * 0.45 * v * _calm_k(s)) * (1.0 - 0.25 * rapid_weight(s) * irregular)

## Largeur de la berge : berges basses (plages de galets) ou abruptes selon l'endroit.
func bank_at(s: float, side: float) -> float:
	if irregular <= 0.0:
		return bank
	return bank * clampf(1.0 + irregular * 0.7 * _n(s * 0.012, 70.0 + side * 40.0) * _calm_k(s), 0.45, 1.8)

## 1 au cœur d'un rapide, 0 ailleurs (transition douce de 15 m).
func rapid_weight(s: float) -> float:
	var w: float = 0.0
	for r in rapids:
		w = maxf(w, smoothstep(r.x - 15.0, r.x, s) * (1.0 - smoothstep(r.y, r.y + 15.0, s)))
	return w

## Profondeur du lit : peu profond dans les rapides, fosses plus profondes ailleurs.
func depth_at(s: float) -> float:
	if irregular <= 0.0:
		return depth
	var pools: float = 1.0 + 0.35 * irregular * _n(s * 0.03, 150.0)
	return depth * pools * (1.0 - 0.6 * rapid_weight(s))

func nearest(x: float, z: float) -> Vector2:
	var p: Vector2 = Vector2(x, z)
	var best: float = INF
	var best_s: float = 0.0
	for i in points.size() - 1:
		var a: Vector2 = points[i]
		var ab: Vector2 = points[i + 1] - a
		var t: float = clampf((p - a).dot(ab) / ab.length_squared(), 0.0, 1.0)
		var d: float = p.distance_to(a + ab * t)
		if d < best:
			best = d
			best_s = _cum[i] + ab.length() * t
	return Vector2(best, best_s)

func distance_to(x: float, z: float) -> float:
	return nearest(x, z).x

func point_at(s: float) -> Vector2:
	s = clampf(s, 0.0, total_length)
	for i in points.size() - 1:
		if s <= _cum[i + 1] or i == points.size() - 2:
			return points[i].lerp(points[i + 1], (s - _cum[i]) / (_cum[i + 1] - _cum[i]))
	return points[0]

func _build_levels() -> void:
	var n: int = int(ceil(total_length / STEP)) + 1
	var raw: PackedFloat32Array = PackedFloat32Array()
	raw.resize(n)
	for k in n:
		var acc: float = 0.0
		for j in range(-5, 6):
			var q: Vector2 = point_at(float(k) * STEP + float(j) * 8.0)
			acc += _gen.natural_height_at(q.x, q.y)
		raw[k] = acc / 11.0 - 1.2
	for k in range(1, n):
		raw[k] = clampf(raw[k], raw[k - 1] - 0.35, raw[k - 1] + 0.35)
	# rapides : l'eau descend de rapids_drop sur la longueur du rapide (et reste plus bas en aval)
	if not rapids.is_empty():
		for k in n:
			var s: float = float(k) * STEP
			var drop: float = 0.0
			for r in rapids:
				drop += rapids_drop * clampf((s - r.x) / maxf(r.y - r.x, 1.0), 0.0, 1.0)
			raw[k] -= drop
	_lv = raw

## Niveau de l'eau à l'abscisse s.
func level_at_s(s: float) -> float:
	if _lv.is_empty():
		_build_levels()
	var f: float = clampf(s, 0.0, total_length) / STEP
	var i: int = mini(int(f), _lv.size() - 2)
	return lerpf(_lv[i], _lv[i + 1], f - float(i))

func apply(h: float, x: float, z: float) -> float:
	var n: Vector2 = nearest(x, z)
	var d: float = n.x
	if irregular <= 0.0:
		var hw0: float = width * 0.5
		if d >= hw0 + bank:
			return h
		var lvl0: float = level_at_s(n.y)
		if d < hw0:
			return lvl0 - depth * (1.0 - 0.5 * pow(d / hw0, 2.0))
		var t0: float = smoothstep(hw0, hw0 + bank, d)
		return lerpf(lvl0 - depth * 0.5, minf(h, lvl0 + 2.2 + (d - hw0) * 0.5), t0)
	if d >= width * 0.5 * (1.0 + irregular * 0.5) + bank * 1.8:
		return h
	var side: float = side_of(x, z, n.y)
	var hw: float = half_width_at(n.y, side)
	var bk: float = bank_at(n.y, side)
	if d >= hw + bk:
		return h
	var lvl: float = level_at_s(n.y)
	var dep: float = depth_at(n.y)
	var lump: float = _n(x * 0.25, z * 0.25) * 0.35 * irregular
	if d < hw:
		# lit : profil arrondi, plus profond du côté de la rive la plus étroite (berge extérieure), bosses de galets
		return lvl - dep * (1.0 - 0.55 * pow(d / hw, 2.0)) + lump
	# berge : une plage basse puis la pente ; berge large = pente douce, berge étroite = talus raide
	var t: float = smoothstep(hw, hw + bk, d)
	var edge: float = lvl - dep * 0.45 + lump
	var beach: float = lvl + 0.25 + (d - hw) * 0.08
	var top: float = minf(h, lvl + 2.2 + (d - hw) * 0.5)
	var mid: float = lerpf(edge, beach, smoothstep(0.0, 0.25, t))
	return lerpf(mid, top, smoothstep(0.25, 1.0, t))

## Poids de la berge (1 dans l'eau, 0 au-delà de la berge) : sert à la boue au bord de l'eau.
func weight(x: float, z: float) -> float:
	if irregular <= 0.0:
		return 1.0 - smoothstep(width * 0.5, width * 0.5 + bank * 0.6, distance_to(x, z))
	var n: Vector2 = nearest(x, z)
	var side: float = side_of(x, z, n.y)
	var hw: float = half_width_at(n.y, side)
	return 1.0 - smoothstep(hw, hw + bank_at(n.y, side) * 0.6, n.x)
