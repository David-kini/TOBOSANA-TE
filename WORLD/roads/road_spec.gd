class_name RoadSpec
extends RefCounted
## Route de terre définie par sa ligne centrale x = f(z), parcourue du sud (z petit) au nord (z grand).
## Le terrain s'aplatit autour de la route (fonction pure : fonctionne secteur par secteur, sans couture).

var base_x: float = 256.0
var half_width: float = 3.5
var blend_width: float = 14.0
var z_min: float = 0.0
var z_max: float = 512.0
var _smooth_h: Dictionary = {}  ## cache altitude lissée par pas de 4 m
var _gen: TerrainGenerator

func center_x(z: float) -> float:
	return base_x + 55.0 * sin(z * 0.012) + 22.0 * sin(z * 0.031 + 1.3)

func tangent_yaw(z: float) -> float:
	var dx: float = center_x(z + 1.0) - center_x(z - 1.0)
	return atan2(dx, 2.0)

func attach(gen: TerrainGenerator) -> void:
	_gen = gen

## Altitude de la route : altitude naturelle lissée sur ±24 m le long de l'axe, pour une pente douce.
func road_height(z: float) -> float:
	var key: int = int(round(z / 4.0))
	if _smooth_h.has(key):
		return _smooth_h[key]
	var zc: float = float(key) * 4.0
	var acc: float = 0.0
	var n: int = 0
	var s: float = -24.0
	while s <= 24.0:
		var zz: float = zc + s
		acc += _gen.natural_height_at(center_x(zz), zz)
		n += 1
		s += 4.0
	var h: float = acc / float(n)
	_smooth_h[key] = h
	return h

func road_height_at(_x: float, z: float) -> float:
	return road_height(z)

func distance_to_road(x: float, z: float) -> float:
	return absf(x - center_x(z))

## Poids de la route (1 sur la chaussée, 0 loin).
func weight(x: float, z: float) -> float:
	var d: float = distance_to_road(x, z)
	return 1.0 - smoothstep(half_width + 1.0, half_width + blend_width, d)
