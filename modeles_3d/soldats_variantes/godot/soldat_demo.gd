extends "res://soldat_test/soldat_main.gd"
## DÉMO RÉACTIONS : même écran de jeu (joystick + TIR / SAUT / ARME / posture), mais 12 soldats PNJ au repos
## (discutent, se disputent, font signe, assis...). Quand le joueur TIRE, ceux qui sont près réagissent :
## ils se baissent ou sursautent, courent vers un abri derrière une caisse (côté opposé au tireur) et s'y cachent.

var reactions: Array = []
const CALMES: Array = ["Parler", "Dispute", "Parler_agite", "Faire_signe", "Triste", "Assis_sol", "Appeler", "Marche_triste", "Parler", "Consoler_genou", "Dispute", "Triste"]
const CAISSES: Array = [[Vector3(-6, 0.6, -12), Vector3(1.6, 1.2, 1.2)], [Vector3(0, 0.6, -14), Vector3(2.2, 1.2, 1.0)], [Vector3(6, 0.6, -12), Vector3(1.6, 1.2, 1.2)],
	[Vector3(-9, 0.6, -6), Vector3(1.2, 1.2, 1.6)], [Vector3(9, 0.6, -6), Vector3(1.2, 1.2, 1.6)], [Vector3(-3, 0.5, -18), Vector3(2.4, 1.0, 1.0)], [Vector3(4, 0.5, -19), Vector3(2.4, 1.0, 1.0)]]

func _spawn_escouade() -> void:
	for e in escouade:
		if is_instance_valid(e):
			e.queue_free()
	escouade.clear()
	for r in reactions:
		if is_instance_valid(r):
			r.queue_free()
	reactions.clear()
	PnjReaction.reservees.clear()
	var places: Array = [Vector3(-2.0, 0.05, -6.0), Vector3(-1.0, 0.05, -6.6), Vector3(2.2, 0.05, -7.0), Vector3(3.0, 0.05, -6.2),
		Vector3(-4.5, 0.05, -9.0), Vector3(4.8, 0.05, -9.5), Vector3(0.5, 0.05, -9.8), Vector3(-0.6, 0.05, -10.4),
		Vector3(-6.5, 0.05, -4.0), Vector3(6.5, 0.05, -3.8), Vector3(1.6, 0.05, -4.2), Vector3(-2.8, 0.05, -12.0)]
	for i in places.size():
		var e: Soldat = Soldat.new()
		e.model_path = _model_path()
		e.variant = 11 + i
		e.position = places[i]
		e.collision_mask = 1
		add_child(e)
		# face au groupe / au joueur, un peu au hasard
		e.rotation.y = randf_range(-PI, PI) if i % 3 == 2 else atan2(-(0.0 - places[i].x), -(2.5 - places[i].z)) + PI
		var r: PnjReaction = PnjReaction.new(e, CALMES[i % CALMES.size()], i % 4 == 3)
		add_child(r)
		reactions.append(r)
		r.calme()
		escouade.append(e)

func _world() -> void:
	super._world()
	for c in CAISSES:
		_box(c[0], c[1], Color(0.36, 0.38, 0.27))
		var centre: Vector3 = c[0]
		var demi: Vector3 = (c[1] as Vector3) * 0.5
		# 4 places d'abri autour de chaque caisse (la bonne est choisie au moment du tir)
		for dv in [Vector3(0, 0, demi.z + 0.65), Vector3(0, 0, -demi.z - 0.55), Vector3(demi.x + 0.65, 0, 0), Vector3(-demi.x - 0.55, 0, 0)]:
			var mk: Marker3D = Marker3D.new()
			mk.position = Vector3(centre.x, 0.05, centre.z) + dv
			mk.set_meta("caisse", Vector3(centre.x, 0.05, centre.z))
			mk.set_meta("demi", demi)
			mk.add_to_group("place_abri")
			add_child(mk)
	_bake_navigation()

## Navigation Godot : maillage de navigation cuit au lancement à partir du sol et des caisses (collisions statiques).
func _bake_navigation() -> void:
	var reg: NavigationRegion3D = NavigationRegion3D.new()
	var nm: NavigationMesh = NavigationMesh.new()
	nm.agent_radius = 0.5
	nm.agent_height = 1.75
	nm.agent_max_climb = 0.25
	nm.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	nm.filter_baking_aabb = AABB(Vector3(-20, -1, -30), Vector3(40, 4, 42))
	var src: NavigationMeshSourceGeometryData3D = NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(nm, src, self)
	NavigationServer3D.bake_from_source_geometry_data(nm, src)
	reg.navigation_mesh = nm
	add_child(reg)

func _player_fire(crouched: bool = false) -> void:
	super._player_fire(crouched)
	if soldat.animator.weapon_id == "machette":
		return
	for r in reactions:
		r.coup_de_feu(soldat.global_position)
	_say("Coup de feu ! Les soldats se mettent à l'abri")
