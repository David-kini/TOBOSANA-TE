class_name PnjReaction
extends Node
## Réaction d'un soldat PNJ aux tirs (même principe que le système de fuite du fil PNJ :
## abris = Marker3D du groupe « place_abri », on choisit une place du côté opposé au tireur).
## calme -> sursaut (se baisser / peur) -> course vers l'abri (contourne la caisse) -> caché ; retour au calme après un long silence.

enum { CALME, SURSAUT, FUITE, CACHE }
var s: Soldat
var etat: int = CALME
var anim_calme: String = "Parler"
var t: float = 0.0
var chemin: Array[Vector3] = []
var bloque_t: float = 0.0
var derniere_pos: Vector3 = Vector3.ZERO
var abri: Node3D = null
var silence: float = 0.0
var pleure: bool = false
const VITESSE: float = 3.1
static var reservees: Dictionary = {}

func _init(soldat: Soldat, calme: String, pleure_au_sol: bool = false) -> void:
	s = soldat
	anim_calme = calme
	pleure = pleure_au_sol

func calme() -> void:
	etat = CALME
	s.move_dir = Vector3.ZERO
	s.animator.go(anim_calme)

## Un coup de feu en « tireur » : réagir si on est assez près.
func coup_de_feu(tireur: Vector3) -> void:
	silence = 0.0
	if etat == FUITE or etat == CACHE:
		return
	var d: float = s.global_position.distance_to(tireur)
	if d > 30.0:
		return
	etat = SURSAUT
	t = randf_range(0.35, 0.9)
	s.move_dir = Vector3.ZERO
	s.animator.go("Se_baisser" if randf() < 0.6 else "Peur")
	_choisir_abri(tireur)

func _choisir_abri(tireur: Vector3) -> void:
	var best: Node3D = null
	# 1er passage : places bien derrière la caisse ; si tout est pris, on accepte les places de côté
	for seuil in [0.35, -0.1]:
		if best != null:
			break
		best = _meilleure_place(tireur, seuil)
	_fin_choix(best)

func _meilleure_place(tireur: Vector3, seuil: float) -> Node3D:
	var best: Node3D = null
	var best_score: float = INF
	for m in s.get_tree().get_nodes_in_group("place_abri"):
		var mk: Node3D = m
		if reservees.has(mk) and reservees[mk] != self:
			continue
		var caisse: Vector3 = mk.get_meta("caisse")
		# la place doit être derrière la caisse par rapport au tireur
		var v1: Vector3 = (caisse - tireur); v1.y = 0
		var v2: Vector3 = (mk.global_position - caisse); v2.y = 0
		if v1.normalized().dot(v2.normalized()) < seuil:
			continue
		var sc: float = s.global_position.distance_to(mk.global_position)
		if sc < best_score:
			best_score = sc
			best = mk
	return best

func _fin_choix(best: Node3D) -> void:
	if abri != null and reservees.get(abri) == self:
		reservees.erase(abri)
	abri = best
	chemin.clear()
	if best == null:
		return
	reservees[best] = self
	# chemin calculé par la navigation Godot (contourne toutes les caisses) ; sinon contournement simple
	var map: RID = s.get_world_3d().navigation_map
	var path: PackedVector3Array = NavigationServer3D.map_get_path(map, s.global_position, best.global_position, true)
	if path.size() >= 2:
		print_verbose("chemin navigation : ", path.size(), " points")
		var prec: Vector3 = s.global_position
		for k in range(1, path.size()):
			var q := Vector3(path[k].x, s.global_position.y, path[k].z)
			if Vector2(q.x - prec.x, q.z - prec.z).length() < 0.15:
				continue  # points en double renvoyés par la navigation
			chemin.append(q)
			prec = q
		var fin := Vector3(best.global_position.x, s.global_position.y, best.global_position.z)
		if chemin.is_empty() or Vector2(chemin[-1].x - fin.x, chemin[-1].z - fin.z).length() > 0.15:
			chemin.append(fin)
		bloque_t = 0.0
		return
	var c: Vector3 = best.get_meta("caisse")
	var demi: Vector3 = best.get_meta("demi")
	var p: Vector3 = s.global_position
	# contournement : si la caisse est entre le soldat et sa place, passer d'abord par le coin le plus proche
	var to_spot: Vector3 = best.global_position - p
	var to_box: Vector3 = c - p
	if to_box.length() < to_spot.length() and absf(to_box.normalized().cross(to_spot.normalized()).y) < 0.6:
		var cotes: Array = [c + Vector3(demi.x + 0.9, 0, 0), c - Vector3(demi.x + 0.9, 0, 0), c + Vector3(0, 0, demi.z + 0.9), c - Vector3(0, 0, demi.z + 0.9)]
		var wp: Vector3 = cotes[0]
		for k in cotes:
			if (k as Vector3).distance_to(p) + (k as Vector3).distance_to(best.global_position) < wp.distance_to(p) + wp.distance_to(best.global_position):
				wp = k
		chemin.append(Vector3(wp.x, p.y, wp.z))
	chemin.append(Vector3(best.global_position.x, p.y, best.global_position.z))

func _process(delta: float) -> void:
	if s == null or not is_instance_valid(s):
		return
	silence += delta
	match etat:
		SURSAUT:
			t -= delta
			if t <= 0.0:
				if chemin.is_empty():
					etat = CACHE
					s.animator.go("Pleurer_genoux" if pleure else "Se_cacher")
				else:
					etat = FUITE
					derniere_pos = s.global_position
					bloque_t = 0.0
					s.animator.go("Courir" if randf() < 0.6 else "Courir_2")
		FUITE:
			var p: Vector3 = s.global_position
			var cible: Vector3 = chemin[0]
			var d: Vector3 = cible - p
			d.y = 0
			# détection de blocage : moins de 15 cm parcourus en 0,8 s → point suivant (ou arrivée si proche de la place)
			bloque_t += delta
			if bloque_t > 0.8:
				var avance: float = Vector2(p.x - derniere_pos.x, p.z - derniere_pos.z).length()
				derniere_pos = p
				bloque_t = 0.0
				if avance < 0.15:
					var fin: Vector3 = chemin[-1]
					if Vector2(fin.x - p.x, fin.z - p.z).length() < 1.2:
						chemin = [fin]
						d = Vector3.ZERO
					elif chemin.size() > 1:
						chemin.pop_front()
						return
			if d.length() < 0.35:
				chemin.pop_front()
				if chemin.is_empty():
					etat = CACHE
					s.move_dir = Vector3.ZERO
					# se tourner dos à la caisse est inutile : on regarde la caisse (accroupi derrière)
					var c: Vector3 = abri.get_meta("caisse")
					s.rotation.y = atan2(-(c.x - p.x), -(c.z - p.z))
					s.animator.go("Pleurer_genoux" if pleure else "Se_cacher")
				return
			s.move_dir = d.normalized() * VITESSE
		CACHE:
			s.move_dir = Vector3.ZERO
			if silence > 14.0:
				if abri != null and reservees.get(abri) == self:
					reservees.erase(abri)
				calme()
