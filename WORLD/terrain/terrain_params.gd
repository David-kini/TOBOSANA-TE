class_name TerrainParams
extends Resource
## Paramètres de génération du terrain. Reproductible via `seed_value`.
## La taille de tuile et le nombre de secteurs sont modifiables sans toucher au reste du système.

@export var seed_value: int = 20260207
@export var tile_size_m: float = 512.0
@export var sectors_per_side: int = 4  ## 4 x 4 = 16 secteurs de 128 m pour une tuile de 512 m
@export var origin: Vector2 = Vector2.ZERO  ## coin (x, z) de la tuile dans le monde

@export var min_cells_per_sector: int = 0  ## plancher de résolution du maillage (zones avec route fine)
@export var min_collision_cells: int = 0  ## plancher de résolution des collisions

# Relief
@export var hill_amplitude_m: float = 38.0
@export var hill_frequency: float = 0.0025
@export var detail_amplitude_m: float = 4.0
@export var detail_frequency: float = 0.02
@export var valley_depth_m: float = 14.0
@export var valley_frequency: float = 0.006
@export var base_height_m: float = 20.0

# Matériaux (pentes en degrés, altitudes en mètres)
@export var rock_slope_deg: float = 40.0
@export var red_earth_max_slope_deg: float = 30.0
@export var farm_height_max_m: float = 38.0
## 0 = terrain nu (latérite domine) ; 1 = sous-bois dense (litière forestière domine).
@export var forest_weight_bias: float = 0.0

func sector_size_m() -> float:
	return tile_size_m / float(sectors_per_side)

func sector_count() -> int:
	return sectors_per_side * sectors_per_side

func to_dict() -> Dictionary:
	return {
		"seed_value": seed_value, "tile_size_m": tile_size_m, "sectors_per_side": sectors_per_side,
		"origin": [origin.x, origin.y], "hill_amplitude_m": hill_amplitude_m,
		"hill_frequency": hill_frequency, "detail_amplitude_m": detail_amplitude_m,
		"detail_frequency": detail_frequency, "valley_depth_m": valley_depth_m,
		"valley_frequency": valley_frequency, "base_height_m": base_height_m,
	}

func save_seed(path: String) -> Error:
	var f: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	f.store_string(JSON.stringify(to_dict(), "\t"))
	return OK

static func load_seed(path: String) -> TerrainParams:
	var p: TerrainParams = TerrainParams.new()
	var f: FileAccess = FileAccess.open(path, FileAccess.READ)
	if f == null:
		return p
	var d: Variant = JSON.parse_string(f.get_as_text())
	if d is Dictionary:
		var dd: Dictionary = d
		p.seed_value = int(dd.get("seed_value", p.seed_value))
		p.tile_size_m = float(dd.get("tile_size_m", p.tile_size_m))
		p.sectors_per_side = int(dd.get("sectors_per_side", p.sectors_per_side))
		var o: Array = dd.get("origin", [0.0, 0.0])
		p.origin = Vector2(float(o[0]), float(o[1]))
	return p
