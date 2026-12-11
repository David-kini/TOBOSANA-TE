class_name ForestScatter
extends Node3D
## Forêt complète réutilisable : arbres procéduraux, sous-bois (modèles Poly Haven), branches tombées, troncs morts, souches.
## Tout est en MultiMesh. Densités et niveau de détail pilotés par le profil graphique. Reproductible par graine.

const Profiles = preload("res://PROFILES/quality_profiles.gd")
const VEG: String = "res://ASSETS/models/vegetation/"
const UNDERSTORY: Array[Dictionary] = [
	{"id": "fern_02", "weight": 0.35},
	{"id": "shrub_03", "weight": 0.25},
	{"id": "grass_medium_02", "weight": 0.25},
	{"id": "shrub_04", "weight": 0.1},
	{"id": "calathea_orbifolia_01", "weight": 0.05},
]
## Vrais arbres Poly Haven (CC0) allégés par TOOLS/lighten_tree.py : "scale" = facteur pour atteindre ~15-20 m.
const REAL_TREES: Array[Dictionary] = [
	{"lods": [VEG + "island_tree_03/island_tree_03_lod0.arbre", VEG + "island_tree_03/island_tree_03_lod1.arbre", VEG + "island_tree_03/island_tree_03_lod2.arbre"], "scale": 8.0, "stretch": 1.35, "weight": 1.0},
	{"lods": [VEG + "island_tree_01/island_tree_01_lod0.arbre", VEG + "island_tree_01/island_tree_01_lod1.arbre", VEG + "island_tree_01/island_tree_01_lod2.arbre"], "scale": 6.5, "stretch": 1.35, "weight": 1.0},
	{"lods": [VEG + "boma/searsia_burchellii/PC_1K/searsia_burchellii_T1.arbre", VEG + "boma/searsia_burchellii/PC_1K/searsia_burchellii_T2.arbre", VEG + "boma/searsia_burchellii/PC_1K/searsia_burchellii_T2.arbre"], "scale": 1.3, "weight": 0.5},
	{"lods": [VEG + "boma/pachira_aquatica_01/PC_1K/pachira_aquatica_01_T1.arbre", VEG + "boma/pachira_aquatica_01/PC_1K/pachira_aquatica_01_T2.arbre", ""], "scale": 1.0, "weight": 0.4},
	{"lods": [VEG + "boma/shrub_02/PC_1K/shrub_02_T1.arbre", VEG + "boma/shrub_02/PC_1K/shrub_02_T2.arbre", ""], "scale": 1.0, "weight": 0.9},
	{"lods": [VEG + "island_tree_02/island_tree_02_lod0.arbre", VEG + "island_tree_02/island_tree_02_lod1.arbre", VEG + "island_tree_02/island_tree_02_lod2.arbre"], "scale": 6.0, "stretch": 1.5, "weight": 0.8},
	{"lods": [VEG + "tree_small_02/tree_small_02_lod0.arbre", VEG + "tree_small_02/tree_small_02_lod1.arbre", VEG + "tree_small_02/tree_small_02_lod2.arbre"], "scale": 1.6, "weight": 0.6},
	## jacaranda : taille réelle (19 m), arbre de ville et de village ; 0 en forêt par défaut
	{"lods": [VEG + "jacaranda_tree/jacaranda_tree_lod0.arbre", VEG + "jacaranda_tree/jacaranda_tree_lod1.arbre", VEG + "jacaranda_tree/jacaranda_tree_lod2.arbre"], "scale": 0.7, "weight": 0.0},
]
## distances de changement de niveau de détail des vrais arbres (m) : proche < 60 < moyen < 170 < loin. "" = rien au loin (petites plantes).
const REAL_LOD_RANGES: Array[float] = [0.0, 60.0, 170.0, 100000.0]
const REAL_CELL_M: float = 64.0
const REAL_NEAR_M: float = 70.0
## Forêt allégée (profil ANDROID_FORET_LEGERE) : mêmes emplacements, mais des maillages procéduraux de quelques dizaines de triangles,
## masqués au-delà de LIGHT_VIS_END mètres. Ajoutée à côté de la forêt actuelle, qui n'est pas modifiée.
const LIGHT_UNDERSTORY: Array[Dictionary] = [
	{"kind": "fern", "variants": 3, "weight": 0.34},
	{"kind": "shrub", "variants": 3, "weight": 0.22},
	{"kind": "grass", "variants": 3, "weight": 0.44},
]
const LIGHT_BIGDEAD: Array[Dictionary] = [
	{"kind": "log", "variants": 3, "weight": 0.6},
	{"kind": "stump", "variants": 2, "weight": 0.4},
]
const LIGHT_VIS_END: float = 80.0
const LIGHT_TREE_CELL: float = 48.0   ## les arbres sont groupés par carrés de 48 m : chaque carré choisit son niveau de détail
const LIGHT_TREE_NEAR: float = 100.0  ## au-delà : arbre à 70 triangles
## Forêt MOYENNE (profil PC_FORET_MOYENNE) : vrais arbres Poly Haven SANS leur niveau 0 (150 k triangles) :
## niveau 1 (~20 k) jusqu'à MID_NEAR_M, niveau 2 (~4 k, feuillage en cartes alpha) jusqu'à MID_FAR_M, puis arbre procédural à 70 triangles.
## Sous-bois et bois mort procéduraux visibles jusqu'à MID_VIS_END.
const MID_NEAR_M: float = 9.0
## Imposteurs (forêt moyenne, au-delà de MID_FAR_M) : 2 cartes croisées (4 triangles) portant une image du vrai arbre (TESTS/bake_imposters.gd).
## Même échelle que le modèle : l'instance reprend la transformation du vrai arbre. rt -> [image, carte_m, cx, cz, base_y]
const IMPOSTERS: Dictionary = {
	0: ["island_tree_03", 2.9934, 0.766, 0.2229, 0.0207],
	1: ["island_tree_01", 5.1135, -0.01, -0.2261, 0.0218],
	5: ["island_tree_02", 4.2023, 0.0716, 0.9206, 0.0256],
	6: ["tree_small_02", 4.6751, 0.3674, 0.7695, 0.0173],
}
static var _imposter_cache: Dictionary = {}
const MID_FAR_M: float = 70.0
const MID_VIS_END: float = 120.0
const SMALL_DEADFALL: Array[String] = ["dry_branches_medium_01"]
const BIG_DEADFALL: Array[String] = ["dead_tree_trunk", "dead_tree_trunk_02", "tree_stump_01", "tree_stump_02"]

@export var scatter_seed: int = 77
@export var mask_seed: int = -1  ## graine du masque de clairières ; -1 = scatter_seed. Mettre la graine du MONDE pour que le masque soit continu entre cellules.
@export var area: Rect2 = Rect2(0, 0, 512, 512)
@export var variants_per_species: int = 2

var biome: ForestBiome
var tree_count: int = 0
var understory_count: int = 0
var deadfall_count: int = 0
var cover_points: Array[Vector3] = []  ## troncs et souches : couvert pour les combats
var _mid: bool = false
var _grove: FastNoiseLite
var tree_points: Array[Vector3] = []  ## pied de chaque arbre (procédural ou modèle) : sert aux tests (le rendu headless ne relit pas les MultiMesh)
var triangle_estimate: int = 0
var build_ms: float = 0.0

var _local_clearings: Array[Vector3] = []  ## clairières qui touchent cette cellule (accélère _site_ok)

func build(gen: TerrainGenerator, profile_name: String, p_biome: ForestBiome = null) -> int:
	var t0: int = Time.get_ticks_usec()
	biome = p_biome if p_biome != null else ForestBiome.dense_jungle()
	var pr: Dictionary = Profiles.PROFILES[profile_name]
	var dens: float = float(pr["vegetation_density"])
	var tree_lod: int = int(pr["forest_tree_lod"])
	var under_k: float = float(pr["forest_understory"])
	var dead_k: float = float(pr["forest_deadfall"])
	var style: String = String(pr.get("forest_style", "standard"))
	_mid = style == "moyenne"
	var light_style: bool = style == "legere" or _mid
	var vis_end: float = MID_VIS_END if _mid else LIGHT_VIS_END
	var far_cells: Dictionary = {}   ## forêt moyenne : arbres à 70 triangles pour le lointain, à la place des vrais arbres   ## forêt allégée (Android) : sous-bois et bois mort procéduraux
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = scatter_seed
	_grove = FastNoiseLite.new()
	_grove.seed = (scatter_seed if mask_seed < 0 else mask_seed) + 41
	_grove.frequency = 0.018
	_grove.fractal_octaves = 2
	var mask: FastNoiseLite = FastNoiseLite.new()
	mask.seed = (scatter_seed if mask_seed < 0 else mask_seed) + 5
	mask.frequency = biome.canopy_noise_freq
	mask.fractal_octaves = 3
	var ha: float = area.size.x * area.size.y / 10000.0
	_local_clearings.clear()
	for c in biome.clearings:
		if area.grow(c.z).has_point(Vector2(c.x, c.y)):
			_local_clearings.append(c)

	# --- Arbres : grille jittérée, masque de clairières, pente, route, clairières explicites.
	var n_species: int = 3
	var variants: int = variants_per_species
	var real_share: float = clampf(biome.real_tree_share * float(pr.get("forest_real", 0.0)), 0.0, 1.0)
	var real_cells: Dictionary = {}  ## "ix,iz,type" -> Array[Transform3D]
	var light_cells: Dictionary = {}  ## forêt allégée : "ix,iz,espèce,variante" -> Array[Transform3D]
	var buckets: Array = []
	for i in n_species * variants:
		buckets.append([] as Array[Transform3D])
	var step: float = biome.spacing_m
	var gx: int = int(area.size.x / step)
	var gz: int = int(area.size.y / step)
	for j in gz:
		for i in gx:
			if rng.randf() > dens:
				continue
			var x: float = area.position.x + (float(i) + rng.randf()) * step
			var z: float = area.position.y + (float(j) + rng.randf()) * step
			if mask.get_noise_2d(x, z) < -biome.canopy_threshold:
				continue
			if biome.grove_strength > 0.0:
				# bosquets : densité modulée par un second bruit plus fin (fin de l'aspect « verger » régulier)
				var gv: float = _grove.get_noise_2d(x, z)
				if rng.randf() > lerpf(1.0, smoothstep(-0.05, 0.35, gv), biome.grove_strength):
					continue
			if not _site_ok(gen, x, z, biome.road_clearance_m):
				continue
			if real_share > 0.0 and rng.randf() < real_share:
				if rng.randf() > biome.real_keep:
					continue
				var rt: int = _pick_real(rng, x, z)
				var rs: float = rng.randf_range(biome.scale_range.x, biome.scale_range.y) * float(REAL_TREES[rt]["scale"])
				if REAL_TREES[rt].has("stretch"):
					rs *= biome.big_tree_scale
				var rh: float = gen.height_at(x, z)
				var rst: float = float(REAL_TREES[rt].get("stretch", 1.0)) * rng.randf_range(0.9, 1.15)
				# silhouettes variées : largeur différente en x et z, légère inclinaison
				var lean: Basis = Basis(Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)).normalized(), rng.randf_range(0.0, 0.07))
				var rb: Basis = lean * Basis(Vector3.UP, rng.randf_range(0.0, TAU)) * Basis.from_scale(Vector3(rs * rng.randf_range(0.85, 1.15), rs * rst, rs * rng.randf_range(0.85, 1.15)))
				var key: String = "%d,%d,%d" % [int((x - area.position.x) / REAL_CELL_M), int((z - area.position.y) / REAL_CELL_M), rt]
				if not real_cells.has(key):
					real_cells[key] = []
				(real_cells[key] as Array).append(Transform3D(rb, Vector3(x, rh - 0.1, z)))
				cover_points.append(Vector3(x, rh, z))
				tree_points.append(Vector3(x, rh, z))
				if _mid and IMPOSTERS.has(rt):
					var ik: String = "%d,%d,%d" % [int((x - area.position.x) / REAL_CELL_M), int((z - area.position.y) / REAL_CELL_M), rt]
					if not far_cells.has(ik):
						far_cells[ik] = []
					(far_cells[ik] as Array).append(Transform3D(rb, Vector3(x, rh - 0.1, z)))
				continue
			var sp: int = _pick(rng, biome.species_weights)
			var vr: int = rng.randi_range(0, variants - 1)
			var s: float = rng.randf_range(biome.scale_range.x, biome.scale_range.y)
			var h: float = gen.height_at(x, z)
			var b: Basis = Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(s, s, s))
			if light_style:
				var lk: String = "%d,%d,%d,%d" % [int((x - area.position.x) / LIGHT_TREE_CELL), int((z - area.position.y) / LIGHT_TREE_CELL), sp, vr]
				if not light_cells.has(lk):
					light_cells[lk] = []
				(light_cells[lk] as Array).append(Transform3D(b, Vector3(x, h - 0.15, z)))
				tree_points.append(Vector3(x, h, z))
				continue
			(buckets[sp * variants + vr] as Array).append(Transform3D(b, Vector3(x, h - 0.15, z)))
			tree_points.append(Vector3(x, h, z))
	for sp in n_species:
		for vr in variants:
			var arr: Array = buckets[sp * variants + vr]
			if arr.is_empty():
				continue
			var mesh: ArrayMesh = TreeFactory.make(sp, vr, tree_lod)
			add_child(_multimesh(mesh, arr, "Arbres_%d_%d" % [sp, vr]))
			tree_count += arr.size()
			triangle_estimate += arr.size() * _tris(mesh)

	if light_style:
		_build_light_trees(light_cells, variants)
	if _mid:
		_build_imposters(far_cells)
	_build_real_trees(real_cells)

	# --- Sous-bois : modèles Poly Haven (fougères, arbustes, herbes).
	var want_under: int = int(biome.understory_per_ha * ha * under_k)
	if want_under > 0:
		if light_style:
			understory_count = _scatter_light(gen, rng, LIGHT_UNDERSTORY, want_under, Vector2(0.7, 1.3), false, false, vis_end, 0.0)
		else:
			understory_count = _scatter_models(gen, rng, UNDERSTORY, want_under, 0.0, 1.5, 0.0, false)

	# --- Branches tombées : modèles + branches procédurales.
	var want_small: int = int(biome.deadfall_per_ha * ha * dead_k)
	if want_small > 0:
		var small_models: Array[Dictionary] = []
		for id in SMALL_DEADFALL:
			small_models.append({"id": id, "weight": 1.0})
		var n_models: int = int(want_small * 0.25)
		if light_style:
			n_models = 0   # le modèle de branches fait 16 000 triangles : on ne garde que les branches procédurales
		else:
			deadfall_count += _scatter_models(gen, rng, small_models, n_models, 0.0, 1.2, 0.05, true)
		deadfall_count += _scatter_branches(gen, rng, want_small - n_models)
	var want_big: int = int(biome.big_deadfall_per_ha * ha * dead_k)
	if want_big > 0 and _mid:
		# forêt moyenne : vrais troncs et souches Poly Haven décimés à ~3 000 triangles (originaux gardés dans leurs dossiers)
		var lm: Array[Dictionary] = []
		for id in BIG_DEADFALL:
			lm.append({"id": id + "_leger", "weight": 1.0})
		var c0: int = get_child_count()
		deadfall_count += _scatter_models(gen, rng, lm, want_big, 0.0, 0.9, 0.1, true, true)
		for ci in range(c0, get_child_count()):
			var cn: MultiMeshInstance3D = get_child(ci) as MultiMeshInstance3D
			if cn != null:
				cn.visibility_range_end = MID_VIS_END * 1.0
				cn.visibility_range_end_margin = 10.0
				cn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	elif want_big > 0 and light_style:
		deadfall_count += _scatter_light(gen, rng, LIGHT_BIGDEAD, want_big, Vector2(0.8, 1.2), true, true, vis_end * 1.6, 0.05)
	elif want_big > 0:
		var big_models: Array[Dictionary] = []
		for id in BIG_DEADFALL:
			big_models.append({"id": id, "weight": 1.0})
		deadfall_count += _scatter_models(gen, rng, big_models, want_big, 0.0, 0.9, 0.1, true, true)
	build_ms = float(Time.get_ticks_usec() - t0) / 1000.0
	return tree_count

## Forêt allégée : un MultiMesh par carré de 48 m, espèce et variante, en deux niveaux (~150 triangles près, 70 triangles loin).
func _build_light_trees(cells: Dictionary, variants: int, far_begin: float = -1.0) -> void:
	for key in cells:
		var kp: PackedStringArray = (key as String).split(",")
		var sp: int = int(kp[2])
		var vr: int = int(kp[3])
		var arr: Array = cells[key]
		var center: Vector3 = Vector3.ZERO
		for t in arr:
			center += (t as Transform3D).origin
		center /= float(arr.size())
		var local: Array = []
		for t in arr:
			var tt: Transform3D = t
			tt.origin -= center
			local.append(tt)
		for lod in ([1] if far_begin > 0.0 else ([0, 2, 1] if _mid else [2, 1])):
			var mesh: ArrayMesh = TreeFactory.make(sp, vr, lod)
			var mi: MultiMeshInstance3D = _multimesh(mesh, local, "ArbreLeger_%s_%d" % [key, lod])
			mi.position = center
			if lod == 0:
				# forêt moyenne : arbre procédural détaillé (~800 triangles) seulement près du joueur
				mi.visibility_range_end = 45.0
				mi.visibility_range_end_margin = 6.0
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			elif lod == 2:
				mi.visibility_range_end = LIGHT_TREE_NEAR
				if _mid:
					mi.visibility_range_begin = 45.0
				mi.visibility_range_end_margin = 12.0
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			else:
				mi.visibility_range_begin = far_begin if far_begin > 0.0 else LIGHT_TREE_NEAR
				mi.visibility_range_begin_margin = 12.0
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
		if far_begin < 0.0:
			tree_count += arr.size()
			triangle_estimate += arr.size() * _tris(TreeFactory.make(sp, vr, 1))

## Forêt moyenne : un MultiMesh d'imposteurs par cellule de 64 m et par type d'arbre, visible au-delà de MID_FAR_M.
func _build_imposters(cells: Dictionary) -> void:
	for key in cells:
		var rt: int = int((key as String).split(",")[2])
		var arr: Array = cells[key]
		var center: Vector3 = Vector3.ZERO
		for t in arr:
			center += (t as Transform3D).origin
		center /= float(arr.size())
		var local: Array = []
		for t in arr:
			var tt: Transform3D = t
			tt.origin -= center
			local.append(tt)
		var mi: MultiMeshInstance3D = _multimesh(_imposter_mesh(rt), local, "Imposteur_%s" % key)
		mi.position = center
		mi.visibility_range_begin = MID_FAR_M
		mi.visibility_range_begin_margin = 10.0
		mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)

static func _imposter_mesh(rt: int) -> ArrayMesh:
	if _imposter_cache.has(rt):
		return _imposter_cache[rt]
	var d: Array = IMPOSTERS[rt]
	var side: float = float(d[1])
	var cx: float = float(d[2])
	var cz: float = float(d[3])
	var y0: float = float(d[4])
	var h: float = side * 0.5
	var verts: PackedVector3Array = PackedVector3Array([
		Vector3(cx - h, y0, cz), Vector3(cx + h, y0, cz), Vector3(cx + h, y0 + side, cz), Vector3(cx - h, y0 + side, cz),
		Vector3(cx, y0, cz - h), Vector3(cx, y0, cz + h), Vector3(cx, y0 + side, cz + h), Vector3(cx, y0 + side, cz - h)])
	var uvs: PackedVector2Array = PackedVector2Array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
	var norms: PackedVector3Array = PackedVector3Array()
	for i in 8:
		norms.append(Vector3.UP)
	var idx: PackedInt32Array = PackedInt32Array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh: ArrayMesh = ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mat: StandardMaterial3D = StandardMaterial3D.new()
	mat.albedo_texture = load("res://ASSETS/textures/imposters/%s.png" % String(d[0]))
	mat.albedo_color = Color(1.25, 1.25, 1.2)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.3
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.roughness = 1.0
	mesh.surface_set_material(0, mat)
	_imposter_cache[rt] = mesh
	return mesh

## Un MultiMesh par cellule de 64 m et par type d'arbre, en deux niveaux de détail (visibility_range sur le nœud).
func _build_real_trees(cells: Dictionary) -> void:
	for key in cells:
		var parts_k: PackedStringArray = (key as String).split(",")
		var rt: int = int(parts_k[2])
		var arr: Array = cells[key]
		var center: Vector3 = Vector3.ZERO
		for t in arr:
			center += (t as Transform3D).origin
		center /= float(arr.size())
		var local: Array = []
		for t in arr:
			var tt: Transform3D = t
			tt.origin -= center
			local.append(tt)
		for lod in 3:
			if _mid and lod == 0:
				continue
			var path: String = REAL_TREES[rt]["lods"][lod]
			if path == "":
				continue
			var plist: Array[Dictionary] = ModelBatch.parts_runtime(path)
			for k in plist.size():
				var mmi: MultiMeshInstance3D = _multimesh(plist[k]["mesh"], _compose(local, plist[k]["xform"]), "ArbreReel_%s_%d_%d" % [key, lod, k])
				mmi.position = center
				mmi.visibility_range_begin = REAL_LOD_RANGES[lod]
				mmi.visibility_range_end = REAL_LOD_RANGES[lod + 1] if (lod < 2 and REAL_TREES[rt]["lods"][lod + 1] != "") or lod == 2 else 260.0
				if _mid:
					mmi.visibility_range_begin = 0.0 if lod == 1 else MID_NEAR_M
					mmi.visibility_range_end = MID_NEAR_M if lod == 1 else MID_FAR_M
					mmi.visibility_range_end_margin = 4.0 if lod == 1 else 8.0
					mmi.visibility_range_begin_margin = 4.0
					mmi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF   # fondu par tramage entre niveaux : pas de saut visible
					mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if lod == 1 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				elif lod == 0:
					mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
				elif lod == 2:
					mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				add_child(mmi)
			if lod == 1:
				tree_count += arr.size()
			if lod == 2:
				triangle_estimate += arr.size() * ModelBatch.triangle_count(plist)

func _pick_real(rng: RandomNumberGenerator, x: float = 0.0, z: float = 0.0) -> int:
	var w: Array[float] = []
	for i in REAL_TREES.size():
		var wi: float = biome.real_weights[i] if biome.real_weights.size() == REAL_TREES.size() else float(REAL_TREES[i]["weight"])
		if biome.grove_strength > 0.0:
			# espèces groupées par taches de 50 à 100 m, comme dans une vraie savane arborée
			wi *= lerpf(1.0, 0.15 + 1.7 * (0.5 + 0.5 * _grove.get_noise_2d(x * 0.35 + float(i) * 517.0, z * 0.35 - float(i) * 313.0)), biome.grove_strength)
		w.append(wi)
	return _pick(rng, w)

func _compose(list: Array, xf: Transform3D) -> Array:
	var out: Array = []
	for t in list:
		out.append((t as Transform3D) * xf)
	return out

func _site_ok(gen: TerrainGenerator, x: float, z: float, road_clear: float) -> bool:
	if gen.road != null and gen.road.distance_to_road(x, z) < road_clear + gen.road.half_width * 0.5:
		return false
	if gen.river != null and gen.river.distance_to(x, z) < gen.river.width * 0.5 + 3.0:
		return false
	if gen.streets != null and gen.streets.edge_distance(x, z) < maxf(road_clear * 0.5, 3.0):
		return false
	for c in _local_clearings:
		if Vector2(x - c.x, z - c.y).length() < c.z:
			return false
	var n: Vector3 = gen.normal_at(x, z)
	return rad_to_deg(acos(clampf(n.y, 0.0, 1.0))) <= biome.max_slope_deg

func _pick(rng: RandomNumberGenerator, weights: Array[float]) -> int:
	var total: float = 0.0
	for w in weights:
		total += w
	var r: float = rng.randf() * total
	for i in weights.size():
		r -= weights[i]
		if r <= 0.0:
			return i
	return weights.size() - 1

func _tris(m: Mesh) -> int:
	var t: int = 0
	for s in m.get_surface_count():
		var idx: Variant = m.surface_get_arrays(s)[Mesh.ARRAY_INDEX]
		if idx != null:
			t += (idx as PackedInt32Array).size() / 3
	return t

## Place `count` instances répartis entre des modèles glTF ; une MultiMesh par partie de modèle.
func _scatter_models(gen: TerrainGenerator, rng: RandomNumberGenerator, models: Array[Dictionary], count: int, min_scale_off: float, max_scale: float, sink: float, tilt: bool, cover: bool = false) -> int:
	var per_model: Array = []
	for m in models:
		per_model.append([] as Array[Transform3D])
	var weights: Array[float] = []
	for m in models:
		weights.append(float(m["weight"]))
	var placed: int = 0
	var tries: int = 0
	while placed < count and tries < count * 6:
		tries += 1
		var x: float = rng.randf_range(area.position.x, area.end.x)
		var z: float = rng.randf_range(area.position.y, area.end.y)
		if not _site_ok(gen, x, z, 4.0):
			continue
		var k: int = _pick(rng, weights)
		var s: float = rng.randf_range(0.7, 1.0) * max_scale
		var n: Vector3 = gen.normal_at(x, z) if tilt else Vector3.UP
		var up_b: Basis = Basis(Quaternion(Vector3.UP, n))
		var b: Basis = up_b * Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(s, s, s))
		var pos: Vector3 = Vector3(x, gen.height_at(x, z) - sink, z)
		(per_model[k] as Array).append(Transform3D(b, pos))
		if cover:
			cover_points.append(pos)
		placed += 1
	for k in models.size():
		var arr: Array = per_model[k]
		if arr.is_empty():
			continue
		var id: String = models[k]["id"]
		var plist: Array[Dictionary] = ModelBatch.parts("%s%s/%s_1k.gltf" % [VEG, id, id])
		for pi in plist.size():
			var part: Dictionary = plist[pi]
			var xf: Transform3D = part["xform"]
			var final: Array = []
			for t in arr:
				final.append((t as Transform3D) * xf)
			add_child(_multimesh(part["mesh"], final, "%s_%d" % [id, pi]))
		triangle_estimate += arr.size() * ModelBatch.triangle_count(plist)
	return placed

## Comme _scatter_models mais avec les maillages procéduraux de TreeFactory.make_light ; un MultiMesh par maillage.
func _scatter_light(gen: TerrainGenerator, rng: RandomNumberGenerator, kinds: Array[Dictionary], count: int, scale_range: Vector2, tilt: bool, cover: bool, vis_end: float, sink: float) -> int:
	var meshes: Array[ArrayMesh] = []
	var weights: Array[float] = []
	for k in kinds:
		for v in int(k["variants"]):
			meshes.append(TreeFactory.make_light(String(k["kind"]), v))
			weights.append(float(k["weight"]) / float(k["variants"]))
	var per: Array = []
	for m in meshes:
		per.append([] as Array[Transform3D])
	var placed: int = 0
	var tries: int = 0
	while placed < count and tries < count * 6:
		tries += 1
		var x: float = rng.randf_range(area.position.x, area.end.x)
		var z: float = rng.randf_range(area.position.y, area.end.y)
		if not _site_ok(gen, x, z, 4.0 if not cover else 4.0):
			continue
		var k: int = _pick(rng, weights)
		var sc: float = rng.randf_range(scale_range.x, scale_range.y)
		var n: Vector3 = gen.normal_at(x, z) if tilt else Vector3.UP
		var b: Basis = Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3(sc, sc, sc))
		var pos: Vector3 = Vector3(x, gen.height_at(x, z) - sink, z)
		(per[k] as Array).append(Transform3D(b, pos))
		if cover:
			cover_points.append(pos)
		placed += 1
	for k in meshes.size():
		var arr: Array = per[k]
		if arr.is_empty():
			continue
		var mi: MultiMeshInstance3D = _multimesh(meshes[k], arr, "Leger_%d" % k)
		mi.visibility_range_end = vis_end
		mi.visibility_range_end_margin = 10.0
		mi.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_DISABLED
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		triangle_estimate += arr.size() * _tris(meshes[k])
	return placed

func _scatter_branches(gen: TerrainGenerator, rng: RandomNumberGenerator, count: int) -> int:
	var variants: int = 4
	var buckets: Array = []
	for i in variants:
		buckets.append([] as Array[Transform3D])
	var placed: int = 0
	var tries: int = 0
	while placed < count and tries < count * 4:
		tries += 1
		var x: float = rng.randf_range(area.position.x, area.end.x)
		var z: float = rng.randf_range(area.position.y, area.end.y)
		if not _site_ok(gen, x, z, 2.0):
			continue
		var n: Vector3 = gen.normal_at(x, z)
		var b: Basis = Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, rng.randf_range(0.0, TAU)).scaled(Vector3.ONE * rng.randf_range(0.7, 1.3))
		(buckets[rng.randi_range(0, variants - 1)] as Array).append(Transform3D(b, Vector3(x, gen.height_at(x, z) - 0.03, z)))
		placed += 1
	for v in variants:
		var arr: Array = buckets[v]
		if arr.is_empty():
			continue
		var mesh: ArrayMesh = TreeFactory.make_fallen_branch(v)
		add_child(_multimesh(mesh, arr, "BranchesTombees_%d" % v))
		triangle_estimate += arr.size() * _tris(mesh)
	return placed

func _multimesh(mesh: Mesh, transforms: Array, node_name: String) -> MultiMeshInstance3D:
	var mm: MultiMesh = MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = transforms.size()
	for i in transforms.size():
		mm.set_instance_transform(i, transforms[i])
	var inst: MultiMeshInstance3D = MultiMeshInstance3D.new()
	inst.multimesh = mm
	inst.name = node_name
	return inst
