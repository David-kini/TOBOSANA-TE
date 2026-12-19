extends Node
## Export du terrain de Kivunda pour la version PSP (outil, rien n'est modifié dans le jeu).
## godot --headless --path . res://SCENES/monde.tscn -- --psp-export=/chemin/sortie.json --carte=kivunda --profil=WEB
## Écrit : hauteurs sur une grille de 4 m, poids des sols (latérite, brun, herbe, roche, rue),
## pieds des arbres de la forêt chargée, dans la zone X0..X0+TAILLE, Z0..Z0+TAILLE.
var X0: float = 100.0   # zone 1 (Kivunda) ; autres zones : --x0=.. --z0=.. --taille=..
var Z0: float = 400.0
var TAILLE: float = 320.0
const PAS: float = 4.0
var monde: Node

func _ready() -> void:
	monde = get_parent()
	while not bool(monde.get("pret")):
		await get_tree().process_frame
	for i in 10:
		await get_tree().process_frame
	var sortie: String = ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--psp-export="):
			sortie = a.substr(13)
		elif a.begins_with("--x0="):
			X0 = float(a.substr(5))
		elif a.begins_with("--z0="):
			Z0 = float(a.substr(5))
		elif a.begins_with("--taille="):
			TAILLE = float(a.substr(9))
	var zone: Node = monde.get("zone")
	var gen: TerrainGenerator = zone.get("streamer").generator
	var n: int = int(TAILLE / PAS) + 1
	var h: Array = []
	var sols: Array = []
	for j in n:
		for i in n:
			var x: float = X0 + float(i) * PAS
			var z: float = Z0 + float(j) * PAS
			var y: float = gen.height_at(x, z)
			h.append(snappedf(y, 0.01))
			var c: Color = gen.material_weights(x, z, y, gen.normal_at(x, z))
			var rue: float = 0.0
			if gen.streets != null:
				rue = gen.streets.weight(x, z)
			if gen.road != null:
				rue = maxf(rue, gen.road.weight(x, z))
			sols.append([snappedf(c.r, 0.01), snappedf(c.g, 0.01), snappedf(c.b, 0.01), snappedf(c.a, 0.01), snappedf(rue, 0.01)])
	var arbres: Array = []
	for f in monde.find_children("*", "ForestScatter", true, false):
		for p in (f as ForestScatter).tree_points:
			if p.x >= X0 and p.x < X0 + TAILLE and p.z >= Z0 and p.z < Z0 + TAILLE:
				arbres.append([snappedf(p.x, 0.1), snappedf(p.y, 0.1), snappedf(p.z, 0.1)])
	var d: Dictionary = {"x0": X0, "z0": Z0, "taille": TAILLE, "pas": PAS, "n": n, "hauteurs": h, "sols": sols, "arbres": arbres}
	var fa: FileAccess = FileAccess.open(sortie, FileAccess.WRITE)
	fa.store_string(JSON.stringify(d))
	fa.close()
	print("PSP_EXPORT ok %d points, %d arbres -> %s" % [h.size(), arbres.size(), sortie])
	get_tree().quit()
