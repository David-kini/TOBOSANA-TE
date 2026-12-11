class_name NavigationLocale
extends Node3D
## Carte de navigation LÉGÈRE autour du joueur (habitants, soldats) : un carré de 150 m recalculé en tâche de fond
## quand le joueur s'est éloigné de 40 m. Sol = grille du terrain (pas de 2,5 m) ; bâtiments, étals, clôtures =
## empreintes au sol découpées dans la carte (obstructions projetées). Rien n'est lu dans les maillages (trop lourd).
## Les obstacles servent aussi d'abris (habitants) et de couverts (soldats).

const TAILLE: float = 150.0
const PAS_SOL: float = 2.5
const REBAKE: float = 40.0

var sol: Callable
var region: NavigationRegion3D
var obstacles: Array[Dictionary] = []    ## {c: Vector2, coins: PackedVector3Array, bas: float, haut: float, demi: float}
var centre_cuit: Vector3 = Vector3.INF
var en_cours: bool = false
var pret: bool = false
var nb_cuissons: int = 0
var derniere_ms: float = 0.0
var _t0: int = 0
var _nm_en_cours: NavigationMesh

func setup(racine: Node, p_sol: Callable) -> void:
	sol = p_sol
	region = NavigationRegion3D.new()
	add_child(region)
	_collecter(racine)

## Empreintes au sol de tous les corps statiques de la carte (sauf le terrain et les véhicules).
func _collecter(racine: Node) -> void:
	for n in racine.find_children("*", "CollisionShape3D", true, false):
		var cs: CollisionShape3D = n
		var p: Node = cs.get_parent()
		if not (p is StaticBody3D) or cs.shape == null:
			continue
		var bb: AABB
		if cs.shape is BoxShape3D:
			var s: Vector3 = (cs.shape as BoxShape3D).size
			bb = AABB(-s * 0.5, s)
		elif cs.shape is ConcavePolygonShape3D:
			var f: PackedVector3Array = (cs.shape as ConcavePolygonShape3D).get_faces()
			if f.is_empty():
				continue
			bb = AABB(f[0], Vector3.ZERO)
			for v in f:
				bb = bb.expand(v)
		elif cs.shape is CylinderShape3D:
			var cy: CylinderShape3D = cs.shape
			bb = AABB(Vector3(-cy.radius, -cy.height * 0.5, -cy.radius), Vector3(cy.radius * 2.0, cy.height, cy.radius * 2.0))
		else:
			continue
		if bb.size.y < 0.6 or bb.size.x > 70.0 or bb.size.z > 70.0 or (bb.size.x < 0.25 and bb.size.z < 0.25):
			continue   # dalles, grandes plaques, poteaux fins : pas des obstacles utiles
		var xf: Transform3D = cs.global_transform
		var coins: PackedVector3Array = PackedVector3Array()
		var bas: float = INF
		var haut: float = -INF
		for k in 4:
			var lp: Vector3 = Vector3(bb.position.x + (bb.size.x if k == 1 or k == 2 else 0.0), bb.position.y, bb.position.z + (bb.size.z if k >= 2 else 0.0))
			var wp: Vector3 = xf * lp
			coins.append(wp)
		for k2 in 2:
			var y: float = (xf * (bb.position + Vector3(0.0, bb.size.y * float(k2), 0.0))).y
			bas = minf(bas, y)
			haut = maxf(haut, y)
		var c3: Vector3 = xf * bb.get_center()
		obstacles.append({"c": Vector2(c3.x, c3.z), "coins": coins, "bas": bas, "haut": haut,
			"demi": maxf(bb.size.x, bb.size.z) * 0.5 * xf.basis.get_scale().x})

## À appeler chaque image (léger) : relance une cuisson quand le joueur s'est éloigné.
func maj(pos: Vector3) -> void:
	if en_cours:
		return
	if centre_cuit == Vector3.INF or Vector2(pos.x - centre_cuit.x, pos.z - centre_cuit.z).length() > REBAKE:
		cuire(pos)

func cuire(pos: Vector3) -> void:
	en_cours = true
	_t0 = Time.get_ticks_msec()
	var centre: Vector3 = Vector3(snappedf(pos.x, PAS_SOL), 0.0, snappedf(pos.z, PAS_SOL))
	var src: NavigationMeshSourceGeometryData3D = NavigationMeshSourceGeometryData3D.new()
	# sol : grille du terrain
	var n: int = int(TAILLE / PAS_SOL)
	var x0: float = centre.x - TAILLE * 0.5
	var z0: float = centre.z - TAILLE * 0.5
	var h: PackedFloat32Array = PackedFloat32Array()
	h.resize((n + 1) * (n + 1))
	for j in n + 1:
		for i in n + 1:
			h[j * (n + 1) + i] = float(sol.call(x0 + float(i) * PAS_SOL, z0 + float(j) * PAS_SOL))
	var faces: PackedVector3Array = PackedVector3Array()
	for j in n:
		for i in n:
			var a: Vector3 = Vector3(x0 + float(i) * PAS_SOL, h[j * (n + 1) + i], z0 + float(j) * PAS_SOL)
			var b: Vector3 = Vector3(a.x + PAS_SOL, h[j * (n + 1) + i + 1], a.z)
			var c: Vector3 = Vector3(a.x, h[(j + 1) * (n + 1) + i], a.z + PAS_SOL)
			var d: Vector3 = Vector3(a.x + PAS_SOL, h[(j + 1) * (n + 1) + i + 1], a.z + PAS_SOL)
			faces.append_array([a, b, c, b, d, c])
	src.add_faces(faces, Transform3D.IDENTITY)
	# obstacles : empreintes projetées
	var r: float = TAILLE * 0.5 + 10.0
	for o in obstacles:
		var oc: Vector2 = o["c"]
		if absf(oc.x - centre.x) > r or absf(oc.y - centre.z) > r:
			continue
		src.add_projected_obstruction(o["coins"], float(o["bas"]) - 0.5, float(o["haut"]) - float(o["bas"]) + 0.5, true)
	var nm: NavigationMesh = NavigationMesh.new()
	nm.cell_size = 0.25
	nm.cell_height = 0.25
	nm.agent_radius = 0.5
	nm.agent_height = 1.75
	nm.agent_max_climb = 0.5
	nm.agent_max_slope = 40.0
	nm.region_min_size = 4.0
	nm.filter_baking_aabb = AABB(Vector3(x0, -1000.0, z0), Vector3(TAILLE, 3000.0, TAILLE))
	_nm_en_cours = nm
	centre_cuit = centre
	NavigationServer3D.bake_from_source_geometry_data_async(nm, src, _cuit)

func _cuit() -> void:
	region.navigation_mesh = _nm_en_cours
	en_cours = false
	pret = true
	nb_cuissons += 1
	derniere_ms = float(Time.get_ticks_msec() - _t0)

## Chemin de a vers b (vide si la carte n'est pas prête ou si b est hors du carré).
func chemin(a: Vector3, b: Vector3) -> PackedVector3Array:
	if not pret:
		return PackedVector3Array()
	var m: RID = get_world_3d().navigation_map
	if NavigationServer3D.map_get_iteration_id(m) == 0:
		return PackedVector3Array()
	return NavigationServer3D.map_get_path(m, a, b, true)

## Obstacles (bâtiments…) proches : Vector3(x, z, demi-taille) pour les abris et les couverts.
func abris_pres(c: Vector2, rayon: float) -> PackedVector3Array:
	var out: PackedVector3Array = PackedVector3Array()
	for o in obstacles:
		var oc: Vector2 = o["c"]
		if oc.distance_to(c) < rayon and float(o["haut"]) - float(o["bas"]) > 1.2 and float(o["demi"]) > 0.8:
			out.append(Vector3(oc.x, oc.y, float(o["demi"])))
	return out
