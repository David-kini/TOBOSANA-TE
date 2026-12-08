class_name StreetNet
extends RefCounted
## Réseau de rues secondaires (village, damier de la ville) : segments + demi-largeurs, rangés dans une grille
## de 64 m pour des requêtes rapides. Sert au sol (terre battue sur la chaussée), à la forêt (pas d'arbres sur les rues)
## et aux rubans goudronnés.

const CELL: float = 64.0
var segs: Array[Dictionary] = []   ## {a: Vector2, b: Vector2, hw: float, paved: bool}
var _grid: Dictionary = {}          ## Vector2i -> Array[int]

func add_polyline(points: PackedVector2Array, width: float, paved: bool = false) -> void:
	for i in points.size() - 1:
		var s: Dictionary = {"a": points[i], "b": points[i + 1], "hw": width * 0.5, "paved": paved}
		segs.append(s)
		var idx: int = segs.size() - 1
		var lo: Vector2 = Vector2(minf(points[i].x, points[i + 1].x), minf(points[i].y, points[i + 1].y)) - Vector2.ONE * (width + 20.0)
		var hi: Vector2 = Vector2(maxf(points[i].x, points[i + 1].x), maxf(points[i].y, points[i + 1].y)) + Vector2.ONE * (width + 20.0)
		for gx in range(int(floor(lo.x / CELL)), int(floor(hi.x / CELL)) + 1):
			for gz in range(int(floor(lo.y / CELL)), int(floor(hi.y / CELL)) + 1):
				var k: Vector2i = Vector2i(gx, gz)
				if not _grid.has(k):
					_grid[k] = []
				(_grid[k] as Array).append(idx)

## Distance au bord de la rue la plus proche (négative sur la chaussée).
func edge_distance(x: float, z: float) -> float:
	var k: Vector2i = Vector2i(int(floor(x / CELL)), int(floor(z / CELL)))
	if not _grid.has(k):
		return INF
	var p: Vector2 = Vector2(x, z)
	var best: float = INF
	for i in _grid[k]:
		var s: Dictionary = segs[i]
		var a: Vector2 = s["a"]
		var ab: Vector2 = (s["b"] as Vector2) - a
		var t: float = clampf((p - a).dot(ab) / maxf(ab.length_squared(), 0.0001), 0.0, 1.0)
		best = minf(best, p.distance_to(a + ab * t) - float(s["hw"]))
	return best

## Poids « terre battue de rue » pour le sol (1 sur la chaussée, 0 à 3 m du bord).
func weight(x: float, z: float) -> float:
	return 1.0 - smoothstep(-0.5, 3.0, edge_distance(x, z))
