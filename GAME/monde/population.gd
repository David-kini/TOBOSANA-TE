class_name Population
extends Node3D
## Fait vivre la carte autour du joueur : habitants (apparaissent entre 25 et 80 m, disparaissent au-delà de 120 m)
## et groupes de combattants du M23 (postés aux places, marchés, hameaux ; apparaissent entre 70 et 170 m,
## repartent au-delà de 240 m s'ils sont vivants). Les soldats tués sont mémorisés (sauvegarde).

signal soldat_tue(s: SoldatM23)

const DOSSIER_PNJ: String = "res://ASSETS/models/characters/pnj/"
## Habitants anonymes (les personnages du scénario seront placés par les missions) : id, nom affiché, enfant, âgé
const CIVILS: Array[Array] = [
	["homme", "Homme", false, false], ["femme", "Femme", false, false], ["vendeuse", "Vendeuse", false, false],
	["cultivateur", "Cultivateur", false, false], ["ouvrier", "Ouvrier", false, false], ["moto_taxi", "Moto-taxi", false, false],
	["etudiant", "Étudiant", false, false], ["etudiante", "Étudiante", false, false], ["enseignante", "Enseignante", false, false],
	["infirmier", "Infirmier", false, false], ["medecin", "Médecin", false, false], ["avocat", "Avocat", false, false],
	["pasteur", "Pasteur", false, false], ["homme_fort", "Commerçant", false, false], ["femme_grande", "Femme", false, false],
	["jeune_pere", "Jeune père", false, false], ["adolescent", "Adolescent", false, false], ["adolescente", "Adolescente", false, false],
	["garcon", "Écolier", true, false], ["fille", "Écolière", true, false], ["petit_garcon", "Petit garçon", true, false],
	["petite_fille", "Petite fille", true, false], ["grand_pere", "Grand-père", false, true], ["grand_mere", "Grand-mère", false, true],
	["vieille_maigre", "Vieille femme", false, true], ["vieux_canne", "Vieil homme", false, true],
]

var carte: String = ""
var sol: Callable
var nb_habitants: int = 14
var modele_soldat: String = "res://ASSETS/models/characters/soldat/soldat_android_normal_v9.glb"
var morts: Dictionary = {}          ## id soldat -> true
var cible: Node3D                   ## joueur ou véhicule conduit
var habitats: PackedVector2Array = PackedVector2Array()
var batiments: PackedVector3Array = PackedVector3Array()
var groupes: Array[Dictionary] = []   ## {id, centre: Vector3, nombre, actif: bool}
var habitants: Array[Habitant] = []
var soldats: Dictionary = {}          ## id groupe -> Array[SoldatM23]
var actif_ennemis: bool = true
var nav: NavigationLocale
var _t: float = 0.0
var _t_proches: float = 0.0
var _file: Array = []   ## soldats à créer : [groupe, indice]
var _proches: PackedVector2Array = PackedVector2Array()   ## points habités entre 25 et 80 m du joueur (recalculés toutes les 2 s)
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

func setup(p_carte: String, p_sol: Callable, lieux: Array[Dictionary]) -> void:
	carte = p_carte
	sol = p_sol
	_rng.seed = hash(carte)
	habitats = Lieux.points_habites(carte)
	batiments = Lieux.batiments(carte)
	nb_habitants = mini(Partie.nb_habitants, int(Partie.reglage("habitants_max", 99)))   # PC_MODESTE : 8 au plus
	if Partie.profil_leger():
		modele_soldat = "res://ASSETS/models/characters/soldat/soldat_android_leger_v9.glb"
	if Partie.profil == "WEB" and ResourceLoader.exists(AvatarPatrick.MODELE_WEB):
		modele_soldat = AvatarPatrick.MODELE_WEB
	# groupes M23 : un par lieu nommé (sauf l'entrée de la carte) + quelques patrouilles sur les points habités
	var gi: int = 0
	for l in lieux:
		if String(l["type"]) == "depart":
			continue
		groupes.append({"id": "g%d" % gi, "centre": Vector3(float(l["x"]), 0.0, float(l["z"])), "nombre": 2 + (gi % 3), "actif": false})
		gi += 1
	if habitats.size() > 0:
		for k in 5:
			var p: Vector2 = habitats[_rng.randi() % habitats.size()]
			groupes.append({"id": "p%d" % k, "centre": Vector3(p.x, 0.0, p.y), "nombre": 2, "actif": false})

func _hauteur(x: float, z: float) -> float:
	return float(sol.call(x, z)) if sol.is_valid() else 0.0

## Appelé par le monde à chaque image.
func maj(pos: Vector3, dt: float) -> void:
	_t -= dt
	if _t > 0.0:
		return
	_t = 0.4
	# habitants
	for h in habitants.duplicate():
		if not is_instance_valid(h):
			habitants.erase(h)
			continue
		if h.global_position.distance_to(pos) > 120.0:
			habitants.erase(h)
			h.queue_free()
	_t_proches -= 0.4
	if _t_proches <= 0.0:
		_t_proches = 2.0
		_proches.clear()
		var p2: Vector2 = Vector2(pos.x, pos.z)
		for h2 in habitats:
			var d2: float = h2.distance_to(p2)
			if d2 > 25.0 and d2 < 80.0:
				_proches.append(h2)
	if habitants.size() < nb_habitants and _proches.size() > 0:
		_ajouter_habitant(pos)
	# soldats : un seul créé par passage (0,4 s)
	if not actif_ennemis:
		return
	if not _file.is_empty():
		var e: Array = _file.pop_front()
		var ge: Dictionary = e[0]
		if bool(ge["actif"]):
			_creer_groupe(ge, int(e[1]))
		return
	for g in groupes:
		var c: Vector3 = g["centre"]
		var d: float = Vector2(c.x - pos.x, c.z - pos.z).length()
		if not bool(g["actif"]) and d > 70.0 and d < 170.0:
			for k in int(g["nombre"]):
				_file.append([g, k])
			g["actif"] = true
			soldats[String(g["id"])] = []
			break
		elif bool(g["actif"]) and d > 240.0:
			_retirer_groupe(g)

## Habitants permis par le profil graphique (WEB : une dizaine seulement, pour un téléchargement plus petit). Vide = tous.
func _civils_du_profil() -> Array:
	var ids: Array = Partie.reglage("civils", []) as Array
	if ids.is_empty():
		return CIVILS
	var r: Array = []
	for c in CIVILS:
		if ids.has(String(c[0])):
			r.append(c)
	return r if not r.is_empty() else CIVILS

func _ajouter_habitant(pos: Vector3) -> void:
	for essai in 6:
		var p: Vector2 = _proches[_rng.randi() % _proches.size()]
		var d: float = p.distance_to(Vector2(pos.x, pos.z))
		if d < 25.0 or d > 80.0:
			continue
		var choix: Array = _civils_du_profil()
		var c: Array = choix[_rng.randi() % choix.size()]
		var h: Habitant = Habitant.new()
		h.modele_path = DOSSIER_PNJ + String(c[0]) + "_android_leger.glb"
		h.nom_affiche = String(c[1])
		h.enfant = bool(c[2])
		h.age = bool(c[3])
		h.sol = sol
		var off: Vector2 = Vector2(_rng.randf_range(-4.0, 4.0), _rng.randf_range(-4.0, 4.0))
		h.position = Vector3(p.x + off.x, _hauteur(p.x + off.x, p.y + off.y) + 0.1, p.y + off.y)
		h.abris = _abris_pres(Vector2(p.x, p.y), 70.0)
		h.nav = nav
		add_child(h)
		habitants.append(h)
		return

func _abris_pres(c: Vector2, r: float) -> PackedVector3Array:
	if nav != null and not nav.obstacles.is_empty():
		return nav.abris_pres(c, r)   # vraies empreintes des bâtiments (collisions)
	var out: PackedVector3Array = PackedVector3Array()
	for b in batiments:
		if Vector2(b.x, b.y).distance_to(c) < r:
			out.append(b)
	return out

## Crée les soldats d'un groupe. `seulement` >= 0 : un seul soldat (apparition étalée, un par passage, pas d'à-coup).
func _creer_groupe(g: Dictionary, seulement: int = -1) -> void:
	g["actif"] = true
	var gid0: String = String(g["id"])
	var liste: Array[SoldatM23] = []
	if soldats.has(gid0):
		for s0 in soldats[gid0]:
			liste.append(s0 as SoldatM23)
	var c: Vector3 = g["centre"]
	for k in int(g["nombre"]):
		if seulement >= 0 and k != seulement:
			continue
		var sid: String = "%s_%d" % [String(g["id"]), k]
		if morts.has(sid):
			continue
		var s: SoldatM23 = SoldatM23.new()
		s.id_soldat = sid
		s.model_path = modele_soldat
		s.variant = absi(hash(carte + sid)) % 40 + 1
		var a: float = float(k) * TAU / float(maxi(1, int(g["nombre"])))
		var x: float = c.x + cos(a) * 4.0
		var z: float = c.z + sin(a) * 4.0
		s.position = Vector3(x, _hauteur(x, z) + 0.2, z)
		s.poste = Vector3(x, 0.0, z)
		s.cible = cible
		s.sol = sol
		s.nav = nav
		s.tue.connect(_sur_mort)
		add_child(s)
		liste.append(s)
	soldats[String(g["id"])] = liste

func _retirer_groupe(g: Dictionary) -> void:
	g["actif"] = false
	_file = _file.filter(func(e: Array) -> bool: return e[0] != g)
	var gid: String = String(g["id"])
	for s in soldats.get(gid, []):
		var sm: SoldatM23 = s
		if is_instance_valid(sm):
			sm.queue_free()
	soldats.erase(gid)

func _sur_mort(s: SoldatM23) -> void:
	morts[s.id_soldat] = true
	soldat_tue.emit(s)

func definir_cible(n: Node3D) -> void:
	cible = n
	for l in soldats.values():
		for s in l:
			if is_instance_valid(s):
				(s as SoldatM23).cible = n

## Un coup de feu en pos : les habitants l'entendent à 70 m, les soldats à 90 m.
func coup_de_feu(pos: Vector3) -> void:
	for h in habitants:
		if is_instance_valid(h):
			h.entendre_tir(pos, 70.0)
	for l in soldats.values():
		for s in l:
			if is_instance_valid(s):
				(s as SoldatM23).entendre_tir(pos, 90.0)

func soldats_vivants() -> Array[SoldatM23]:
	var out: Array[SoldatM23] = []
	for l in soldats.values():
		for s in l:
			if is_instance_valid(s) and (s as SoldatM23).etat != SoldatM23.Etat.MORT:
				out.append(s)
	return out

## Tout retirer (chargement d'une sauvegarde sur la même carte).
func vider() -> void:
	for h in habitants:
		if is_instance_valid(h):
			h.queue_free()
	habitants.clear()
	for g in groupes:
		if bool(g["actif"]):
			_retirer_groupe(g)
