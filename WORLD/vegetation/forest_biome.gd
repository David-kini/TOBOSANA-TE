class_name ForestBiome
extends Resource
## Description d'une forêt : réutilisable pour tous les chapitres (une carte = un biome + une graine).

@export var biome_name: String = "dense_jungle"
@export var spacing_m: float = 7.5              ## pas de la grille de placement des arbres
@export var species_weights: Array[float] = [0.4, 0.4, 0.2]  ## grand, moyen, jeune
@export var scale_range: Vector2 = Vector2(0.85, 1.3)
@export var canopy_noise_freq: float = 0.012    ## fréquence du masque (clairières naturelles)
@export var canopy_threshold: float = 0.3       ## un arbre est retiré où le bruit < -seuil : plus HAUT = MOINS de clairières (forêt plus dense)
@export var understory_per_ha: float = 900.0    ## fougères, arbustes, herbes (modèles Poly Haven)
@export var deadfall_per_ha: float = 260.0      ## branches tombées, troncs, souches
@export var big_deadfall_per_ha: float = 22.0   ## troncs morts et souches (servent de couvert)
@export var real_tree_share: float = 1.0
@export var real_keep: float = 0.55             ## les vrais arbres sont grands : on garde une partie des emplacements (sous-bois visible)
@export var max_slope_deg: float = 32.0
## transmis au TerrainGenerator pour pousser le sol vers la litière (0 = latérite nue, 1 = forêt dense)
@export var terrain_forest_bias: float = 0.0
@export var road_clearance_m: float = 7.0
@export var clearings: Array[Vector3] = []
@export var real_weights: Array[float] = []      ## poids des vrais arbres (vide = poids par défaut de ForestScatter.REAL_TREES)
@export var grove_strength: float = 0.0        ## 0 = arbres répartis partout ; 1 = bosquets serrés et espaces ouverts, espèces groupées par taches
@export var big_tree_scale: float = 1.0          ## facteur sur les grands arbres (forêt dense = 1 ; village, champs = plus petits)      ## (x, z, rayon) : zones dégagées pour les combats ou les camps

static func dense_jungle() -> ForestBiome:
	var b: ForestBiome = ForestBiome.new()
	b.biome_name = "dense_jungle"
	b.spacing_m = 4.5
	b.real_keep = 0.88
	b.terrain_forest_bias = 0.78
	b.understory_per_ha = 1200.0
	b.deadfall_per_ha = 320.0
	return b

static func light_forest() -> ForestBiome:
	var b: ForestBiome = ForestBiome.new()
	b.biome_name = "light_forest"
	b.spacing_m = 10.5
	b.species_weights = [0.25, 0.5, 0.25]
	b.canopy_threshold = 0.1
	b.understory_per_ha = 500.0
	b.deadfall_per_ha = 180.0
	return b

static func mountain_forest() -> ForestBiome:
	var b: ForestBiome = ForestBiome.new()
	b.biome_name = "mountain_forest"
	b.spacing_m = 9.0
	b.species_weights = [0.15, 0.55, 0.3]
	b.scale_range = Vector2(0.7, 1.1)
	b.understory_per_ha = 380.0
	b.deadfall_per_ha = 300.0
	b.max_slope_deg = 38.0
	return b

static func by_name(n: String) -> ForestBiome:
	match n:
		"light_forest":
			return light_forest()
		"mountain_forest":
			return mountain_forest()
		_:
			return dense_jungle()
