class_name TerrainGenerator
extends RefCounted
## Fonction de hauteur pure, définie en coordonnées monde. Deux secteurs voisins échantillonnent
## donc exactement les mêmes valeurs sur leur frontière : aucune couture, quelle que soit la résolution.

var params: TerrainParams
var _hills: FastNoiseLite
var _detail: FastNoiseLite
var _valley: FastNoiseLite
var road: RoadSpec = null  ## route facultative qui aplatit le terrain
var river: RiverSpec = null  ## rivière facultative qui creuse le terrain
var pads: Array[Dictionary] = []  ## plateformes plates (village, poste) : x, z, r, blend, h

func _init(p: TerrainParams) -> void:
	params = p
	_hills = FastNoiseLite.new()
	_hills.seed = p.seed_value
	_hills.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_hills.fractal_type = FastNoiseLite.FRACTAL_FBM
	_hills.fractal_octaves = 4
	_hills.frequency = p.hill_frequency
	_detail = FastNoiseLite.new()
	_detail.seed = p.seed_value + 101
	_detail.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_detail.frequency = p.detail_frequency
	_valley = FastNoiseLite.new()
	_valley.seed = p.seed_value + 202
	_valley.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_valley.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	_valley.fractal_octaves = 2
	_valley.frequency = p.valley_frequency

func set_road(r: RoadSpec) -> void:
	road = r
	r.attach(self)

func set_river(r: RiverSpec) -> void:
	river = r
	r.attach(self)

## Aplatit une zone circulaire à l'altitude actuelle de son centre (route et rivière comprises).
func add_pad(x: float, z: float, r: float, blend: float = 16.0) -> void:
	var hb: float = base_height_at(x, z)
	if road != null and road.distance_to_road(x, z) < r + blend:
		hb = road.road_height_at(x, z)
	pads.append({"x": x, "z": z, "r": r, "blend": blend, "h": hb})

func base_height_at(x: float, z: float) -> float:
	var h: float = natural_height_at(x, z)
	if road != null:
		var w: float = road.weight(x, z)
		if w > 0.0:
			h = lerpf(h, road.road_height_at(x, z), w)
	if river != null:
		h = river.apply(h, x, z)
	return h

func height_at(x: float, z: float) -> float:
	var h: float = base_height_at(x, z)
	for p in pads:
		var d: float = Vector2(x - float(p["x"]), z - float(p["z"])).length()
		var w: float = 1.0 - smoothstep(float(p["r"]), float(p["r"]) + float(p["blend"]), d)
		if w > 0.0:
			h = lerpf(h, float(p["h"]), w)
	return h

func natural_height_at(x: float, z: float) -> float:
	var h: float = params.base_height_m
	h += _hills.get_noise_2d(x, z) * params.hill_amplitude_m
	# Petites vallées : le bruit "ridged" creuse des lignes d'écoulement.
	h -= (1.0 - absf(_valley.get_noise_2d(x, z))) * params.valley_depth_m * 0.5
	h += _detail.get_noise_2d(x, z) * params.detail_amplitude_m
	return h

func normal_at(x: float, z: float) -> Vector3:
	var e: float = 1.0
	var dx: float = height_at(x + e, z) - height_at(x - e, z)
	var dz: float = height_at(x, z + e) - height_at(x, z - e)
	return Vector3(-dx, 2.0 * e, -dz).normalized()

## Poids des 4 matériaux (rouge, brun, herbe, roche) selon pente et altitude. Somme = 1.
func material_weights(x: float, z: float, h: float, n: Vector3) -> Color:
	var slope_deg: float = rad_to_deg(acos(clampf(n.y, 0.0, 1.0)))
	var rock: float = smoothstep(params.rock_slope_deg - 4.0, params.rock_slope_deg + 4.0, slope_deg)
	var flat: float = 1.0 - rock
	var low: float = 1.0 - smoothstep(params.farm_height_max_m - 10.0, params.farm_height_max_m + 10.0, h)
	var patch: float = _detail.get_noise_2d(x * 0.5 + 500.0, z * 0.5) * 0.5 + 0.5
	var red: float = flat * low * (0.45 + 0.55 * (1.0 - patch)) * (1.0 - smoothstep(params.red_earth_max_slope_deg - 5.0, params.red_earth_max_slope_deg + 5.0, slope_deg) * 0.4)
	var brown: float = flat * low * patch * 0.35
	var grass: float = flat * (1.0 - low) * 0.9 + flat * low * 0.15
	if road != null:
		var rw: float = road.weight(x, z)
		red *= (1.0 - rw)
		grass *= (1.0 - rw)
		rock *= (1.0 - rw * 0.8)
		brown = brown * (1.0 - rw) + rw * 1.4
	# biais forestier : litière (grass=B) domine dans les forêts denses ; latérite recule
	var fb: float = params.forest_weight_bias
	if fb > 0.0:
		red = red * (1.0 - fb * 0.90)
		brown = brown * (1.0 - fb * 0.55) + fb * 0.08
		grass = grass + (1.0 - grass - rock) * fb * 0.88
	if river != null:
		var wr: float = river.weight(x, z)
		if wr > 0.0:
			red *= 1.0 - wr
			grass *= 1.0 - wr
			brown = brown * (1.0 - wr) + wr * 1.2
	var total: float = red + brown + grass + rock
	if total <= 0.0001:
		return Color(0, 0, 1, 0)
	return Color(red / total, brown / total, grass / total, rock / total)
