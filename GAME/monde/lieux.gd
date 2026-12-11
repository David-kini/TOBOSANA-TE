class_name Lieux
extends RefCounted
## Lieux nommés de chaque carte (villes, villages, places, marchés, hameaux), lus dans PLANS/zone_<carte>_plan.json.
## Servent au choix « où aller » du menu, aux points de sauvegarde et au placement des habitants et des soldats.

static func chemin_plan(carte: String) -> String:
	return "res://PLANS/zone_%s_plan.json" % carte

static func plan(carte: String) -> Dictionary:
	var p: String = chemin_plan(carte)
	if not FileAccess.file_exists(p):
		return {}
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
	return v as Dictionary if v is Dictionary else {}

## [{nom, x, z, rayon, type}] ; le premier est toujours le départ de la carte.
static func de_carte(carte: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var d: Dictionary = plan(carte)
	if d.is_empty():
		return out
	var vus: Dictionary = {}
	for o in d.get("objets", []):
		var od: Dictionary = o
		var t: String = String(od.get("type", ""))
		var nom: String = String(od.get("nom", od.get("name", "")))
		var rayon: float = float(od.get("rayon", od.get("rayon_degage", 0.0)))
		match t:
			"depart":
				nom = "Entrée de la carte"
				rayon = 10.0
			"place":
				if nom == "" or nom == "cour":
					continue
			"hameau", "site", "poste":
				rayon = maxf(rayon, 20.0)
			_:
				continue
		if vus.has(nom):
			vus[nom] = int(vus[nom]) + 1
			nom = "%s (%d)" % [nom, int(vus[nom])]
		else:
			vus[nom] = 1
		var l: Dictionary = {"nom": nom, "x": float(od["x"]), "z": float(od["z"]), "rayon": rayon, "type": t}
		if t == "depart":
			out.push_front(l)
		else:
			out.append(l)
	return out

## Points habités (places, étals, cours, bâtiments) : là où les habitants vivent.
static func points_habites(carte: String) -> PackedVector2Array:
	var pts: PackedVector2Array = PackedVector2Array()
	var d: Dictionary = plan(carte)
	for o in d.get("objets", []):
		var od: Dictionary = o
		var t: String = String(od.get("type", ""))
		if t in ["place", "etal", "kiosque", "hameau", "civils", "maison", "batiment", "parcelle", "site"]:
			pts.append(Vector2(float(od["x"]), float(od["z"])))
	# rues : un point tous les 25 m (les gens marchent aussi le long des rues)
	for r in d.get("rues", []):
		var rd: Dictionary = r
		var p: Array = rd.get("points", [])
		for i in range(p.size() - 1):
			var a: Vector2 = Vector2(float(p[i][0]), float(p[i][1]))
			var b: Vector2 = Vector2(float(p[i + 1][0]), float(p[i + 1][1]))
			var n: int = maxi(1, int(a.distance_to(b) / 25.0))
			for k in n:
				pts.append(a.lerp(b, float(k) / float(n)))
	return pts

## Bâtiments (abris possibles quand on tire) : x, z, demi-taille approximative.
static func batiments(carte: String) -> PackedVector3Array:
	var out: PackedVector3Array = PackedVector3Array()
	var d: Dictionary = plan(carte)
	for o in d.get("objets", []):
		var od: Dictionary = o
		var t: String = String(od.get("type", ""))
		if t in ["batiment", "maison", "kiosque", "etal"]:
			out.append(Vector3(float(od["x"]), float(od["z"]), 2.5 if t in ["kiosque", "etal"] else 4.5))
	return out
