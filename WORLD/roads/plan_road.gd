class_name PlanRoad
extends RoadSpec
## Route de terre définie par une ligne brisée (points x, z du plan de zone). L'altitude est lissée le long de l'axe.

const STEP: float = 4.0
var points: PackedVector2Array = PackedVector2Array()
var total_length: float = 0.0
var _cum: PackedFloat32Array = PackedFloat32Array()
var _hs: PackedFloat32Array = PackedFloat32Array()
var river_ref: RiverSpec = null  ## la route descend vers la rivière pour atteindre le pont
var bridge_s: float = -1.0       ## pont haut : abscisse du milieu du pont (-1 = aucun)
var bridge_h: float = 0.0        ## altitude du tablier
var bridge_half: float = 30.0    ## demi-longueur du tablier ; rampes de 70 m de chaque côté

func set_points(p: PackedVector2Array) -> void:
	points = p
	_cum = PackedFloat32Array()
	_cum.append(0.0)
	for i in range(1, points.size()):
		_cum.append(_cum[i - 1] + points[i - 1].distance_to(points[i]))
	total_length = _cum[_cum.size() - 1]

func attach(gen: TerrainGenerator) -> void:
	_gen = gen
	_hs = PackedFloat32Array()

## x = distance à l'axe, y = abscisse curviligne du point le plus proche.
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

func point_at(s: float) -> Vector2:
	s = clampf(s, 0.0, total_length)
	for i in points.size() - 1:
		if s <= _cum[i + 1] or i == points.size() - 2:
			var seg: float = _cum[i + 1] - _cum[i]
			return points[i].lerp(points[i + 1], (s - _cum[i]) / seg)
	return points[0]

## Direction de la route (yaw Godot : 0 = +Z) à l'abscisse s.
func yaw_at(s: float) -> float:
	var a: Vector2 = point_at(s - 2.0)
	var b: Vector2 = point_at(s + 2.0)
	return atan2(b.x - a.x, b.y - a.y)

func distance_to_road(x: float, z: float) -> float:
	return nearest(x, z).x

func _build_heights() -> void:
	var n: int = int(ceil(total_length / STEP)) + 1
	var raw: PackedFloat32Array = PackedFloat32Array()
	raw.resize(n)
	for k in n:
		var acc: float = 0.0
		for j in range(-6, 7):
			var q: Vector2 = point_at(float(k) * STEP + float(j) * 4.0)
			acc += _gen.natural_height_at(q.x, q.y)
		raw[k] = acc / 13.0
	for pass_i in 3:
		var sm: PackedFloat32Array = raw.duplicate()
		for k in range(2, n - 2):
			sm[k] = (raw[k - 2] + raw[k - 1] + raw[k] + raw[k + 1] + raw[k + 2]) / 5.0
		raw = sm
	_hs = raw

func height_at_s(s: float) -> float:
	if _hs.is_empty():
		_build_heights()
	var f: float = clampf(s, 0.0, total_length) / STEP
	var i: int = mini(int(f), _hs.size() - 2)
	return lerpf(_hs[i], _hs[i + 1], f - float(i))

func road_height_at(x: float, z: float) -> float:
	var s: float = nearest(x, z).y
	var h: float = height_at_s(s)
	if river_ref != null:
		var q: Vector2 = point_at(s)
		var rn: Vector2 = river_ref.nearest(q.x, q.y)
		var hw: float = river_ref.width * 0.5
		var w: float = 1.0 - smoothstep(hw + 2.0, hw + 34.0, rn.x)
		h = lerpf(h, river_ref.level_at_s(rn.y) + 2.0, w)
	if bridge_s >= 0.0:
		var wb: float = 1.0 - smoothstep(bridge_half, bridge_half + 70.0, absf(s - bridge_s))
		h = lerpf(h, bridge_h, wb)
	return h
