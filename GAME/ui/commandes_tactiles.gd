class_name CommandesTactiles
extends Control
## Commandes tactiles du jeu sur téléphone (maquette Android du 15/12), à côté du clavier et de la souris.
## À gauche : joystick (flottant ou fixe), bouton courir, second bouton de tir. À droite : tir (on peut aussi
## glisser le doigt dessus pour viser), viser, s'accroupir, sauter, recharger, changer d'arme, interagir, pause.
## Le reste de la moitié droite de l'écran sert à regarder autour.
## Plusieurs doigts en même temps : chaque toucher est suivi par son index. Tout est dessiné ici (_draw),
## sans Control enfant, pour ne pas dépendre de la gestion du multitouche des boutons.
## En voiture : joystick = gaz et volant, bouton de saut = frein, interagir = descendre.

const T = preload("res://GAME/ui/theme_makila.gd")

var monde: Node = null
var joueur: Joueur = null
var _touches: Dictionary = {}          ## index -> {role, pos, depart}
var _centre_joy: Vector2 = Vector2.ZERO
var _vec_joy: Vector2 = Vector2.ZERO
var _joy_actif: bool = false
var _course: bool = false
var _boutons: Array[Dictionary] = []   ## {id, c: Vector2, r: float, rect: bool, texte}
var _presses: Dictionary = {}          ## id -> true pendant l'appui

const RAYON_JOY: float = 118.0

func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func _process(_dt: float) -> void:
	if get_parent() is CanvasLayer:
		position = Vector2.ZERO
		size = get_viewport_rect().size
	_placer()
	if joueur != null:
		var en_voiture: Vehicule = monde.get("vehicule") if monde != null else null
		if en_voiture != null:
			en_voiture.tactile_gaz = -_vec_joy.y
			en_voiture.tactile_volant = -_vec_joy.x
			en_voiture.tactile_frein = _presses.has("saut")
			joueur.tactile_dir = Vector2.ZERO
		else:
			joueur.tactile_dir = _vec_joy
		joueur.tactile_course = _course
	queue_redraw()

## Positions des boutons pour la taille d'écran actuelle (mesures de la maquette × 2, écran de 720 px de haut).
func _placer() -> void:
	var w: float = size.x
	var h: float = size.y
	var en_voiture: bool = monde != null and monde.get("vehicule") != null
	var action: String = String(monde.get("_action")) if monde != null else ""
	_boutons.clear()
	_boutons.append({"id": "pause", "c": Vector2(w - 70, 62), "r": 38.0, "rect": true, "texte": "II"})
	if action != "" or en_voiture:
		_boutons.append({"id": "agir", "c": Vector2(w - 442, h - 322), "r": 46.0, "rect": false, "texte": "E"})
	if en_voiture:
		_boutons.append({"id": "saut", "c": Vector2(w - 172, h - 172), "r": 84.0, "rect": false, "texte": "FREIN"})
		return
	_boutons.append({"id": "tir", "c": Vector2(w - 172, h - 172), "r": 84.0, "rect": false, "texte": ""})
	_boutons.append({"id": "viser", "c": Vector2(w - 342, h - 242), "r": 50.0, "rect": false, "texte": ""})
	_boutons.append({"id": "accroupi", "c": Vector2(w - 328, h - 124), "r": 44.0, "rect": false, "texte": "C"})
	_boutons.append({"id": "saut", "c": Vector2(w - 106, h - 330), "r": 46.0, "rect": false, "texte": ""})
	_boutons.append({"id": "recharger", "c": Vector2(w - 232, h - 340), "r": 40.0, "rect": false, "texte": "R"})
	_boutons.append({"id": "arme", "c": Vector2(w - 114, h - 444), "r": 32.0, "rect": true, "texte": "ARME"})
	_boutons.append({"id": "machette", "c": Vector2(w - 232, h - 444), "r": 32.0, "rect": false, "texte": ""})
	_boutons.append({"id": "courir", "c": Vector2(202, h - 354), "r": 34.0, "rect": false, "texte": ""})
	_boutons.append({"id": "tir2", "c": Vector2(78, h - 334), "r": 46.0, "rect": false, "texte": ""})

func _bouton_sous(p: Vector2) -> String:
	for b in _boutons:
		var c: Vector2 = b["c"]
		var r: float = float(b["r"])
		if bool(b["rect"]):
			if absf(p.x - c.x) < r * 2.4 and absf(p.y - c.y) < r * 1.2:
				return String(b["id"])
		elif p.distance_to(c) < r * 1.15:
			return String(b["id"])
	return ""

func _input(e: InputEvent) -> void:
	if not is_visible_in_tree() or joueur == null:
		return
	if e is InputEventScreenTouch:
		var t: InputEventScreenTouch = e
		if t.pressed:
			_appui(t.index, t.position)
		else:
			_relache(t.index)
		get_viewport().set_input_as_handled()
	elif e is InputEventScreenDrag:
		var d: InputEventScreenDrag = e
		if not _touches.has(d.index):
			return
		var tc: Dictionary = _touches[d.index]
		match String(tc["role"]):
			"joy":
				_vec_joy = ((d.position - _centre_joy) / RAYON_JOY).limit_length(1.0)
				_vec_joy = Vector2(_vec_joy.x, _vec_joy.y)
			"regard", "tir":
				joueur.regarder(d.relative)
		tc["pos"] = d.position
		get_viewport().set_input_as_handled()

func _appui(index: int, p: Vector2) -> void:
	var id: String = _bouton_sous(p)
	if id != "":
		_touches[index] = {"role": "tir" if id == "tir" else "bouton", "id": id, "pos": p}
		_presses[id] = true
		_action(id, true)
		return
	if p.x < size.x * 0.45:
		var fixe: Vector2 = Vector2(198, size.y - 178)
		if Partie.joystick == "fixe":
			if p.distance_to(fixe) > RAYON_JOY * 1.6:
				return
			_centre_joy = fixe
		else:
			_centre_joy = p
		_joy_actif = true
		_vec_joy = ((p - _centre_joy) / RAYON_JOY).limit_length(1.0)
		_touches[index] = {"role": "joy", "pos": p}
	else:
		_touches[index] = {"role": "regard", "pos": p}

func _relache(index: int) -> void:
	if not _touches.has(index):
		return
	var tc: Dictionary = _touches[index]
	_touches.erase(index)
	match String(tc["role"]):
		"joy":
			_joy_actif = false
			_vec_joy = Vector2.ZERO
		"bouton", "tir":
			var id: String = String(tc["id"])
			_presses.erase(id)
			_action(id, false)

func _action(id: String, appui: bool) -> void:
	match id:
		"tir", "tir2":
			joueur.tactile_tir = appui or _presses.has("tir") or _presses.has("tir2")
		"saut":
			if appui:
				joueur.tactile_saut = true
		"viser":
			if appui:
				joueur.tactile_vise = not joueur.tactile_vise
		"accroupi":
			if appui:
				joueur.accroupi = not joueur.accroupi
		"recharger":
			if appui:
				joueur.recharger()
		"arme":
			if appui:
				joueur.choisir_arme("machette" if joueur.arme == "ak" else "ak")
		"machette":   # accès direct à la machette (maquette : petit bouton à gauche de « AK ⇄ »)
			if appui:
				joueur.choisir_arme("ak" if joueur.arme == "machette" else "machette")
		"courir":
			if appui:
				_course = not _course
		"agir":
			if appui and monde != null:
				monde.call("interagir")
		"pause":
			if appui and monde != null:
				_tout_relacher()
				monde.call("ouvrir_pause")

func _tout_relacher() -> void:
	_touches.clear()
	_presses.clear()
	_vec_joy = Vector2.ZERO
	_joy_actif = false
	if joueur != null:
		joueur.tactile_tir = false
		joueur.tactile_dir = Vector2.ZERO

func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and not visible:
		_tout_relacher()

# ------------------------------------------------------------------ dessin
func _draw() -> void:
	var f: Font = T.police(true, 600)
	# joystick
	var c: Vector2 = _centre_joy if _joy_actif else Vector2(198, size.y - 178)
	draw_circle(c, RAYON_JOY, Color(0.04, 0.05, 0.045, 0.22))
	draw_arc(c, RAYON_JOY, 0, TAU, 64, Color(1, 1, 1, 0.35), 3.0, true)
	var k: Vector2 = c + _vec_joy * RAYON_JOY * 0.6 + Vector2(0, -0.0)
	draw_circle(k, 46, Color(1, 1, 1, 0.3))
	draw_arc(k, 46, 0, TAU, 48, Color(1, 1, 1, 0.6), 3.0, true)
	for b in _boutons:
		var id: String = String(b["id"])
		var p: Vector2 = b["c"]
		var r: float = float(b["r"])
		var presse: bool = _presses.has(id) or (id == "viser" and joueur != null and joueur.tactile_vise) or (id == "courir" and _course) or (id == "accroupi" and joueur != null and joueur.accroupi)
		var a_feu: float = {"tir": 0.35, "tir2": 0.25, "agir": 0.3}.get(id, 0.0)
		var remp: Color = Color(T.ACCENT, 0.55 if presse else a_feu)
		if remp.a == 0.0:
			remp = Color(0.04, 0.05, 0.045, 0.62 if presse else 0.42)
		var bord: Color = Color(1, 0.71, 0.59, 0.8) if id == "tir" else Color(1, 1, 1, 0.5)
		if bool(b["rect"]):
			var rr: Rect2 = Rect2(p - Vector2(r * (2.3 if id == "arme" else 1.0), r), Vector2(r * (4.6 if id == "arme" else 2.0), r * 2.0))
			draw_style_box(T.boite(remp, bord, 12, 3, 0, 0), rr)
		else:
			draw_circle(p, r + 3.0, Color(0, 0, 0, 0.14))   # ombre douce : le bouton se détache sur un fond clair
			draw_circle(p, r, remp)
			draw_arc(p, r - 1.5, 0, TAU, 48, bord, 3.0, true)
		var blanc: Color = Color(1, 1, 1, 0.95)
		match id:
			"tir", "tir2", "viser":
				var rc: float = r * (0.42 if id != "viser" else 0.5)
				draw_arc(p, rc, 0, TAU, 32, blanc, 3.0, true)
				draw_circle(p, 3.5, blanc)
				if id != "viser":
					for v in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
						draw_line(p + v * rc * 0.55, p + v * rc * 1.45, blanc, 3.0)
				else:
					draw_line(p + Vector2(-rc * 0.6, 0), p + Vector2(rc * 0.6, 0), blanc, 3.0)
					draw_line(p + Vector2(0, -rc * 0.6), p + Vector2(0, rc * 0.6), blanc, 3.0)
			"saut":
				_chevron(p + Vector2(0, 6), r * 0.42, blanc)
			"courir":
				_chevron(p + Vector2(0, -2), r * 0.38, blanc)
				_chevron(p + Vector2(0, 12), r * 0.38, blanc)
			"accroupi":   # personnage accroupi (tête, dos, jambes pliées)
				var u: float = r * 0.46 / 12.0
				var o: Vector2 = p - Vector2(12, 12) * u
				draw_arc(o + Vector2(12, 5) * u, 2.2 * u, 0, TAU, 16, blanc, 3.0, true)
				draw_polyline(PackedVector2Array([o + Vector2(12, 8) * u, o + Vector2(12, 13) * u, o + Vector2(16, 16) * u, o + Vector2(16, 20) * u]), blanc, 3.0, true)
				draw_polyline(PackedVector2Array([o + Vector2(12, 13) * u, o + Vector2(8, 15) * u, o + Vector2(8, 20) * u]), blanc, 3.0, true)
			"agir":   # main ouverte
				var u2: float = r * 0.5 / 12.0
				var o2: Vector2 = p - Vector2(12, 12.5) * u2
				for doigt in [[8.0, 6.0, 12.0], [12.0, 5.0, 11.0], [16.0, 8.0, 12.0]]:
					var x: float = float(doigt[0])
					draw_line(o2 + Vector2(x, float(doigt[1])) * u2, o2 + Vector2(x, float(doigt[2]) + 2.0) * u2, blanc, 3.0)
					draw_circle(o2 + Vector2(x, float(doigt[1])) * u2, 1.5, blanc)
				draw_polyline(PackedVector2Array([o2 + Vector2(20, 9) * u2, o2 + Vector2(20, 14) * u2, o2 + Vector2(17, 19.5) * u2, o2 + Vector2(12, 21) * u2, o2 + Vector2(8, 19.5) * u2, o2 + Vector2(4, 13) * u2, o2 + Vector2(6, 12.5) * u2, o2 + Vector2(8, 14) * u2]), blanc, 3.0, true)
			"machette":   # lame + manche
				var u3: float = r * 0.46 / 12.0
				var o3: Vector2 = p - Vector2(12, 12) * u3
				draw_line(o3 + Vector2(4, 20) * u3, o3 + Vector2(8, 16) * u3, blanc, 4.0)
				draw_polyline(PackedVector2Array([o3 + Vector2(8, 16) * u3, o3 + Vector2(19, 5) * u3, o3 + Vector2(17, 12) * u3, o3 + Vector2(11, 18) * u3, o3 + Vector2(8, 16) * u3]), blanc, 2.5, true)
			"recharger":
				draw_arc(p, r * 0.45, -PI * 0.2, PI * 1.45, 24, blanc, 3.5, true)
				draw_line(p + Vector2(r * 0.45, -r * 0.05), p + Vector2(r * 0.45, -r * 0.48), blanc, 3.5)
				draw_line(p + Vector2(r * 0.45, -r * 0.05), p + Vector2(r * 0.05, -r * 0.05), blanc, 3.5)
			_:
				var t: String = String(b["texte"])
				if id == "arme" and joueur != null:
					t = ("AK  ⇄" if joueur.arme == "ak" else "MACHETTE")
				var fs: int = 26 if t.length() <= 2 else 21
				var tw: float = f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
				draw_string(f, p + Vector2(-tw * 0.5, fs * 0.36), t, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, blanc)

func _chevron(p: Vector2, r: float, c: Color) -> void:
	draw_polyline(PackedVector2Array([p + Vector2(-r, r * 0.5), p + Vector2(0, -r * 0.5), p + Vector2(r, r * 0.5)]), c, 4.0, true)
