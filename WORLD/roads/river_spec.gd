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
	var hw: float = width * 0.5
	if d >= hw + bank:
		return h
	var lvl: float = level_at_s(n.y)
	if d < hw:
		return lvl - depth * (1.0 - 0.5 * pow(d / hw, 2.0))
	var t: float = smoothstep(hw, hw + bank, d)
	var edge: float = lvl - depth * 0.5
	return lerpf(edge, minf(h, lvl + 2.2 + (d - hw) * 0.5), t)

## Poids de la berge (1 dans l'eau, 0 au-delà de la berge) : sert à la boue au bord de l'eau.
func weight(x: float, z: float) -> float:
	return 1.0 - smoothstep(width * 0.5, width * 0.5 + bank * 0.6, distance_to(x, z))
