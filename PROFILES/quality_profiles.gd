extends Node
## Quatre profils graphiques. Les valeurs sont des points de départ, à mesurer avant toute annonce.

const PROFILES: Dictionary = {
	"PC_ULTRA": {"shadow_distance": 200.0, "view_distance": 1500.0, "vegetation_density": 1.0, "max_npcs": 60, "texture_scale": 1.0,
		"terrain_cells_per_sector": 64, "terrain_load_radius": 4, "terrain_collision_radius": 2, "terrain_lod_near_radius": 2, "terrain_max_loads_per_update": 4, "forest_tree_lod": 0, "forest_real": 1.0, "forest_understory": 1.0, "forest_deadfall": 1.0, "terrain_textured": true},
	"PC_LIGHT": {"shadow_distance": 100.0, "view_distance": 800.0, "vegetation_density": 0.6, "max_npcs": 40, "texture_scale": 0.75,
		"terrain_cells_per_sector": 32, "terrain_load_radius": 2, "terrain_collision_radius": 1, "terrain_lod_near_radius": 1, "terrain_max_loads_per_update": 2, "forest_tree_lod": 0, "forest_real": 1.0, "forest_understory": 0.5, "forest_deadfall": 0.6, "terrain_textured": true},
	"ANDROID": {"shadow_distance": 40.0, "view_distance": 400.0, "vegetation_density": 0.3, "max_npcs": 20, "texture_scale": 0.5,
		"terrain_cells_per_sector": 16, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 1, "terrain_max_loads_per_update": 1, "forest_tree_lod": 1, "forest_real": 0.0, "forest_understory": 0.12, "forest_deadfall": 0.25, "terrain_textured": false},
	## Android avec forêt ALLÉGÉE (ajouté à côté d'ANDROID, qui reste inchangé) : arbres procéduraux ~300 triangles,
	## sous-bois et bois mort procéduraux (quelques dizaines de triangles), masqués au-delà de 80 m.
	"ANDROID_FORET_LEGERE": {"shadow_distance": 40.0, "view_distance": 400.0, "vegetation_density": 0.3, "max_npcs": 20, "texture_scale": 0.5,
		"terrain_cells_per_sector": 16, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 1, "terrain_max_loads_per_update": 1, "forest_tree_lod": 2, "forest_real": 0.0, "forest_understory": 0.3, "forest_deadfall": 0.4, "forest_style": "legere", "terrain_textured": false},
	## PC avec forêt ALLÉGÉE (ajouté à côté de PC_LIGHT, inchangé) : calibré pour un Intel HD 4600
	## (cible <= 1-2 M triangles, <= 800 appels). Forêt procédurale légère, ombres courtes, vue 500 m.
	"PC_FORET_LEGERE": {"shadow_distance": 50.0, "view_distance": 500.0, "vegetation_density": 0.45, "max_npcs": 30, "texture_scale": 0.5,
		"terrain_cells_per_sector": 16, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 1, "terrain_max_loads_per_update": 1, "forest_tree_lod": 2, "forest_real": 0.0, "forest_understory": 0.4, "forest_deadfall": 0.5, "forest_style": "legere", "terrain_textured": true},
	## PC forêt MOYENNE (à côté de PC_FORET_LEGERE, inchangé) : vrais arbres Poly Haven en niveaux 1-2 (sans le niveau 0), feuillage en
	## cartes alpha, sous-bois et bois mort procéduraux visibles à 120 m ; ombres limitées à 40 m. Cible ~1 M triangles, < 800 appels.
	"PC_FORET_MOYENNE": {"shadow_distance": 40.0, "view_distance": 500.0, "vegetation_density": 0.45, "max_npcs": 30, "texture_scale": 0.5,
		"terrain_cells_per_sector": 16, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 1, "terrain_max_loads_per_update": 1, "forest_tree_lod": 2, "forest_real": 1.0, "forest_understory": 0.7, "forest_deadfall": 0.8, "forest_style": "moyenne", "terrain_textured": true},
	## PC MODESTE (15/12, ajouté à côté des autres, rien n'est retiré) : mesuré à 2-5 FPS sur l'Intel HD 4600 de dev avec PC_FORET_LEGERE.
	## Plantes et pierres Poly Haven simplifiées (<= plantes_tris_max triangles), 3 fois moins nombreuses, sans ombre ;
	## ombres du soleil en 1 tranche jusqu'à 35 m ; vue 320 m cachée par la brume ; image 3D calculée à 75 % puis agrandie.
	"PC_MODESTE": {"shadow_distance": 35.0, "view_distance": 320.0, "vegetation_density": 0.3, "max_npcs": 20, "texture_scale": 0.5,
		"terrain_cells_per_sector": 16, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 1, "terrain_max_loads_per_update": 1, "forest_tree_lod": 2, "forest_real": 0.0, "forest_understory": 0.2, "forest_deadfall": 0.3, "forest_style": "legere", "terrain_textured": true,
		"terrain_extra_max": 1, "plantes_densite": 0.33, "plantes_tris_max": 900, "plantes_vis": 0.5, "plantes_ombres": false, "plantes_teintes": 2,
		"ombres_tranches": 1, "brume_loin": true, "echelle_3d": 0.75, "camera_loin": 320.0, "habitants_max": 8, "batiments_cellule": 96.0},
	## WEB (16/12, ajouté à côté des autres, rien n'est retiré) : version jouable dans le navigateur (Godot Web, WebGL 2).
	## « Navigateur d'abord » : graphismes simples, aucune ombre, vue courte cachée par la brume, peu de plantes,
	## personnages légers seulement, image 3D calculée à 70 % puis agrandie. Choisi tout seul quand le jeu tourne dans un navigateur.
	"WEB": {"shadow_distance": 0.0, "view_distance": 200.0, "vegetation_density": 0.15, "max_npcs": 10, "texture_scale": 0.25,
		"terrain_cells_per_sector": 8, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 0, "terrain_max_loads_per_update": 1, "forest_tree_lod": 2, "forest_real": 0.0, "forest_understory": 0.12, "forest_deadfall": 0.2, "forest_style": "legere", "terrain_textured": true,
		"terrain_extra_max": 0, "plantes_densite": 0.15, "plantes_tris_max": 400, "plantes_vis": 0.35, "plantes_ombres": false, "plantes_teintes": 1,
		"ombres": false, "sol_leger": true, "arbres_isoles_lod": 2, "brume_loin": true, "echelle_3d": 0.6, "camera_loin": 200.0, "habitants_max": 6, "batiments_cellule": 96.0,
		"plantes_exclues": ["shrub_01", "shrub_04", "anthurium_botany_01", "calathea_orbifolia_01", "nettle_plant", "namaqualand_stones_01", "stone_01"],
		"civils": ["homme", "femme", "vendeuse", "cultivateur", "jeune_pere", "etudiante", "garcon", "fille", "grand_pere", "grand_mere"]},
	## Android ultra léger avec forêt allégée (ajouté à côté d'ANDROID_ULTRA_LIGHT, inchangé).
	"ANDROID_ULTRA_LIGHT_FORET_LEGERE": {"shadow_distance": 0.0, "view_distance": 200.0, "vegetation_density": 0.1, "max_npcs": 10, "texture_scale": 0.25,
		"terrain_cells_per_sector": 8, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 0, "terrain_max_loads_per_update": 1, "forest_tree_lod": 2, "forest_real": 0.0, "forest_understory": 0.15, "forest_deadfall": 0.15, "forest_style": "legere", "terrain_textured": false},
	"ANDROID_ULTRA_LIGHT": {"shadow_distance": 0.0, "view_distance": 200.0, "vegetation_density": 0.1, "max_npcs": 10, "texture_scale": 0.25,
		"terrain_cells_per_sector": 8, "terrain_load_radius": 1, "terrain_collision_radius": 1, "terrain_lod_near_radius": 0, "terrain_max_loads_per_update": 1, "forest_tree_lod": 1, "forest_real": 0.0, "forest_understory": 0.0, "forest_deadfall": 0.08, "terrain_textured": false},
}

var _current: String = ""

func detect_auto() -> String:
	if OS.has_feature("web"):
		return "WEB"
	if OS.has_feature("android"):
		return "ANDROID"
	return "PC_LIGHT"

func apply_profile(profile_name: String) -> void:
	if not PROFILES.has(profile_name):
		push_warning("Profil inconnu: %s" % profile_name)
		return
	_current = profile_name

func current_name() -> String:
	return _current

func get_value(key: String) -> Variant:
	return PROFILES[_current][key]
