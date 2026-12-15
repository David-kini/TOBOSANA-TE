class_name Hud
extends CanvasLayer
## Affichage tête haute (maquette Android du 15/12) : lieu / mission en haut à gauche, boussole en haut au centre,
## santé en bas à gauche, munitions en bas à droite, viseur, messages, consigne d'action, sous-titres des dialogues,
## voile rouge quand on est touché, compteur de vitesse en voiture, images par seconde (option).
## Avec les commandes tactiles (mode_tactile), la santé et les munitions laissent la place au joystick et aux boutons.

const T = preload("res://GAME/ui/theme_makila.gd")

var mode_tactile: bool = false
var bas_g: VBoxContainer          ## santé (nom gardé pour les tests)
var _racine: Control
var _sante: ProgressBar
var _sante_txt: Label
var _munitions: Label
var _reserve: Label
var _arme_txt: Label
var _bloc_munitions: VBoxContainer
var _viseur: Control
var _boussole: HBoxContainer
var _cap: Label
var _lieu_panneau: PanelContainer
var _lieu_titre: Label
var _lieu: Label
var _action_panneau: PanelContainer
var _action: Label
var _messages: VBoxContainer
var _voile: ColorRect
var _fps: Label
var _vitesse: Label
var _dialogue_panneau: PanelContainer
var _dialogue: Label
var _t_dialogue: float = 0.0
var _rouge: float = 0.0
var _aide: Label
var monde: Node = null            ## pour la mini-carte (habitants, M23, drapeaux)
var _carte: Control               ## mini-carte ronde en haut à gauche (maquette)
var _pos: Vector3 = Vector3.ZERO
var _yaw: float = 0.0
var _bande_boussole: TextureRect
var _sauve: HBoxContainer          ## « Sauvegarde auto » en haut à droite, quelques secondes
var _t_sauve: float = 0.0
var _action_rond: Label
var _vignette: TextureRect

func _ready() -> void:
	layer = 5
	_racine = Control.new()
	_racine.theme = T.theme()
	_racine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_racine)
	# vignette : bords de l'image assombris, comme une caméra de cinéma (sous tout le reste du HUD)
	_vignette = TextureRect.new()
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_vignette.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_vignette.stretch_mode = TextureRect.STRETCH_SCALE
	var gt: GradientTexture2D = GradientTexture2D.new()
	gt.width = 256
	gt.height = 256
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.08, 0.5)
	var gv: Gradient = Gradient.new()
	gv.set_color(0, Color(0, 0, 0, 0))
	gv.set_color(1, Color(0, 0, 0, 0.5))
	gv.add_point(0.55, Color(0, 0, 0, 0))
	gt.gradient = gv
	_vignette.texture = gt
	_racine.add_child(_vignette)
	_voile = ColorRect.new()
	_voile.color = Color(0.6, 0.0, 0.0, 0.0)
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_voile)
	# viseur : quatre traits
	_viseur = Control.new()
	_viseur.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_viseur.custom_minimum_size = Vector2(44, 44)
	_viseur.size = Vector2(44, 44)
	_viseur.draw.connect(func() -> void:
		var c: Vector2 = Vector2(22, 22)
		var col: Color = Color(1, 1, 1, _viseur.modulate.a)
		for v in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
			_viseur.draw_line(c + v * 8.0 + Vector2(1, 1), c + v * 20.0 + Vector2(1, 1), Color(0, 0, 0, 0.5), 3.0)
			_viseur.draw_line(c + v * 8.0, c + v * 20.0, Color.WHITE, 2.5))
	_racine.add_child(_viseur)
	# mini-carte
	_carte = Control.new()
	_carte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_carte.size = Vector2(184, 184)
	_carte.draw.connect(_dessiner_carte)
	_racine.add_child(_carte)
	# bande sombre derrière la boussole (dégradé transparent → noir → transparent)
	_bande_boussole = T.degrade(PackedColorArray([Color(0, 0, 0, 0), Color(0, 0, 0, 0.35), Color(0, 0, 0, 0)]), PackedFloat32Array([0.0, 0.5, 1.0]))
	_racine.add_child(_bande_boussole)
	# lieu / mission
	_lieu_panneau = PanelContainer.new()
	_lieu_panneau.add_theme_stylebox_override("panel", T.boite(Color(0.04, 0.05, 0.045, 0.4), Color(0, 0, 0, 0), 8, 0, 16, 8))
	_lieu_panneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_lieu_panneau)
	var lv: VBoxContainer = VBoxContainer.new()
	lv.add_theme_constant_override("separation", 0)
	_lieu_panneau.add_child(lv)
	_lieu_titre = T.texte("", 24, true, T.ACCENT2, 500)
	lv.add_child(_lieu_titre)
	_lieu = T.texte("", 23)
	_lieu.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_lieu.custom_minimum_size = Vector2(428, 0)
	_ombre(_lieu)
	lv.add_child(_lieu)
	# boussole
	_boussole = HBoxContainer.new()
	_boussole.add_theme_constant_override("separation", 30)
	_boussole.alignment = BoxContainer.ALIGNMENT_CENTER
	_boussole.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_boussole)
	for i in 5:
		var l: Label = T.texte("", 24, true, T.ACCENT2 if i == 2 else Color("e9e2d6"), 600 if i == 2 else 500)
		l.custom_minimum_size = Vector2(40, 0)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_ombre(l)
		_boussole.add_child(l)
	_cap = T.texte("", 18, false, Color("e9e2d6"))
	_cap.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ombre(_cap)
	_racine.add_child(_cap)
	# santé
	bas_g = VBoxContainer.new()
	bas_g.add_theme_constant_override("separation", 6)
	bas_g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(bas_g)
	_sante_txt = T.texte("SANTÉ", 22, false, Color("e9e2d6"), 500)
	_ombre(_sante_txt)
	bas_g.add_child(_sante_txt)
	_sante = T.barre(1.0, 12, Color("e9e2d6"))
	_sante.custom_minimum_size = Vector2(300, 12)
	_sante.add_theme_stylebox_override("background", T.boite(Color(1, 1, 1, 0.2), Color(0, 0, 0, 0), 0, 0, 0, 0))
	_sante.add_theme_stylebox_override("fill", T.boite(Color("e9e2d6"), Color(0, 0, 0, 0), 0, 0, 0, 0))
	bas_g.add_child(_sante)
	# munitions
	_bloc_munitions = VBoxContainer.new()
	_bloc_munitions.add_theme_constant_override("separation", -6)
	_bloc_munitions.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_bloc_munitions)
	var mh: HBoxContainer = HBoxContainer.new()
	mh.alignment = BoxContainer.ALIGNMENT_END
	mh.add_theme_constant_override("separation", 8)
	_bloc_munitions.add_child(mh)
	_munitions = T.texte("", 50, true, T.ENCRE, 500)
	_ombre(_munitions)
	mh.add_child(_munitions)
	_reserve = T.texte("", 28, true, Color("d0c8bb"), 500)
	_reserve.size_flags_vertical = Control.SIZE_SHRINK_END
	_ombre(_reserve)
	mh.add_child(_reserve)
	_arme_txt = T.texte("", 21, false, Color("e2dbcf"), 500)
	_arme_txt.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ombre(_arme_txt)
	_bloc_munitions.add_child(_arme_txt)
	_vitesse = T.texte("", 40, true)
	_vitesse.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ombre(_vitesse)
	_racine.add_child(_vitesse)
	_fps = T.texte("", 20, false, Color("e9e2d6"), 600)
	_fps.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ombre(_fps)
	_racine.add_child(_fps)
	# consigne d'action (« E : parler… »)
	_action_panneau = PanelContainer.new()
	_action_panneau.add_theme_stylebox_override("panel", T.boite(Color(0.04, 0.05, 0.045, 0.55), Color(1, 1, 1, 0.35), 40, 2, 8, 8))
	_action_panneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_action_panneau)
	var ah: HBoxContainer = HBoxContainer.new()
	ah.add_theme_constant_override("separation", 16)
	_action_panneau.add_child(ah)
	_action_rond = T.texte("!", 28, true, Color("140c08"), 700)
	_action_rond.custom_minimum_size = Vector2(52, 52)
	_action_rond.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_action_rond.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var rond: StyleBoxFlat = T.boite(T.ACCENT, Color(0, 0, 0, 0), 26, 0, 0, 0)
	_action_rond.add_theme_stylebox_override("normal", rond)
	ah.add_child(_action_rond)
	_action = T.texte("", 24)
	_action.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	ah.add_child(_action)
	var fin: Control = Control.new()
	fin.custom_minimum_size = Vector2(8, 0)
	ah.add_child(fin)
	# « Sauvegarde auto »
	_sauve = HBoxContainer.new()
	_sauve.add_theme_constant_override("separation", 12)
	_sauve.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_sauve)
	var pt: Control = Control.new()
	pt.custom_minimum_size = Vector2(16, 16)
	pt.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	pt.draw.connect(func() -> void: pt.draw_circle(Vector2(8, 8), 8, T.VERT))
	_sauve.add_child(pt)
	var ls: Label = T.texte("Sauvegarde auto", 21, false, Color("e9e2d6"))
	_ombre(ls)
	_sauve.add_child(ls)
	_sauve.modulate.a = 0.0
	# sous-titres
	_dialogue_panneau = PanelContainer.new()
	_dialogue_panneau.add_theme_stylebox_override("panel", T.boite(Color(0, 0, 0, 0.6), Color(0, 0, 0, 0), 8, 0, 22, 10))
	_dialogue_panneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_dialogue_panneau)
	_dialogue = T.texte("", 26)
	_dialogue.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_dialogue.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dialogue_panneau.add_child(_dialogue)
	_messages = VBoxContainer.new()
	_messages.custom_minimum_size = Vector2(700, 0)
	_messages.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_messages)
	_aide = T.texte(_texte_aide(), 18, false, Color(1, 1, 1, 0.75))
	_ombre(_aide)
	_racine.add_child(_aide)

## Rappel des touches en bas de l'écran (PC), d'après Paramètres > Touches.
func _texte_aide() -> String:
	var n: Callable = func(id: String) -> String: return Partie.nom_touche(Partie.touche(id))
	return "%s%s%s%s marcher · %s courir · %s accroupi · %s tirer · %s viser · %s recharger · %s/%s armes · %s agir · %s caméra · %s sauver · %s charger · %s FPS · Échap menu" % [
		n.call("avancer"), n.call("gauche"), n.call("reculer"), n.call("droite"), n.call("courir"), n.call("accroupir"), n.call("tirer"), n.call("viser"),
		n.call("recharger"), n.call("arme_ak"), n.call("arme_machette"), n.call("agir"), n.call("camera"), n.call("sauver"), n.call("charger"), n.call("fps")]

var _fps_min: float = 999.0
var _fps_min_aff: float = 0.0
var _fps_t: float = 0.0
var _gpu: String = ""
## Compteur de la version de test : images/s, minimum sur 2 s, durée d'une image, carte graphique.
func _texte_fps() -> String:
	var dt: float = get_process_delta_time()
	if dt > 0.0:
		_fps_min = minf(_fps_min, 1.0 / dt)
	_fps_t += dt
	if _fps_t >= 2.0:
		_fps_min_aff = _fps_min
		_fps_min = 999.0
		_fps_t = 0.0
	if _gpu == "":
		_gpu = RenderingServer.get_video_adapter_name().replace("(R)", "").replace("(TM)", "").strip_edges()
		if _gpu.length() > 32:
			_gpu = _gpu.substr(0, 32) + "…"
	var f: float = Engine.get_frames_per_second()
	return "%d FPS · min %d · %.1f ms\n%s" % [int(f), int(_fps_min_aff if _fps_min_aff > 0.0 else f), 1000.0 / maxf(f, 1.0), _gpu]

func _ombre(l: Label) -> void:
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
	l.add_theme_constant_override("outline_size", 6)

func message(t: String, duree: float = 3.5) -> void:
	var l: Label = T.texte(t, 26, false, T.ENCRE, 600)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_ombre(l)
	_messages.add_child(l)
	if _messages.get_child_count() > 4:
		_messages.get_child(0).queue_free()
	var tw: Tween = l.create_tween()
	tw.tween_interval(duree)
	tw.tween_property(l, "modulate:a", 0.0, 0.6)
	tw.tween_callback(l.queue_free)

func dialogue(t: String) -> void:
	_dialogue.text = t
	_dialogue.add_theme_font_size_override("font_size", [22, 26, 32][clampi(Partie.taille_sous_titres, 0, 2)])
	_t_dialogue = 5.0

## Petit témoin « Sauvegarde auto » (3 s), comme dans la maquette.
func sauvegarde_auto() -> void:
	_t_sauve = 3.0

func touche() -> void:
	_rouge = minf(_rouge + 0.35, 0.6)

func maj(j: Joueur, en_vehicule: Vehicule, lieu: String, heure: float, action: String) -> void:
	_sante.value = j.sante / Joueur.SANTE_MAX
	if en_vehicule != null:
		_bloc_munitions.visible = false
		_vitesse.text = "%d km/h" % int(absf(en_vehicule.vitesse) * 3.6)
		_viseur.visible = false
	else:
		_vitesse.text = ""
		_bloc_munitions.visible = true
		_viseur.visible = true
		if j.arme == "machette":
			_munitions.text = "MACHETTE"
			_reserve.text = ""
			_arme_txt.text = "CORPS À CORPS"
		else:
			_munitions.text = str(j.munitions)
			_reserve.text = "/ %d" % j.reserve
			_arme_txt.text = "AK · RECHARGEMENT…" if j._recharge > 0.0 else ("AK · EN VISÉE" if j.vise else "AK · RAFALE")
		_viseur.modulate.a = 0.35 if j.vise else 0.9
		_viseur.queue_redraw()
	_yaw = j.yaw if en_vehicule == null else en_vehicule.rotation.y + PI
	_pos = j.global_position if en_vehicule == null else en_vehicule.global_position
	_texte_boussole(_yaw)
	_carte.queue_redraw()
	var hh: int = int(heure)
	if Partie.mission != "":
		_lieu_titre.text = "OBJECTIF"
		_lieu.text = "%s · %s · %02d h %02d" % [Partie.mission, lieu, hh, int((heure - float(hh)) * 60.0)]
	else:
		_lieu_titre.text = "EXPLORATION LIBRE"
		_lieu.text = "%s · %02d h %02d" % [lieu, hh, int((heure - float(hh)) * 60.0)]
	_action.text = action.substr(action.find(" : ") + 3) if mode_tactile and action.find(" : ") >= 0 else action
	if not mode_tactile and Engine.get_process_frames() % 60 == 0:
		_aide.text = _texte_aide()
	_action_panneau.visible = action != ""
	_fps.text = _texte_fps() if Partie.afficher_fps else ""

## Place les éléments selon la taille réelle de l'écran (les ancres ne marchent pas sous un CanvasLayer sans Control parent).
func _disposer() -> void:
	var t: Vector2 = get_viewport().get_visible_rect().size
	_racine.size = t
	_voile.size = t
	_vignette.size = t
	_viseur.position = t * 0.5 - Vector2(22, 22)
	# disposition de la maquette (mesures × 2) : mini-carte 184 px en haut à gauche, objectif à sa droite
	_carte.position = Vector2(32, 24)
	_lieu_panneau.position = Vector2(240, 28)
	_lieu_panneau.size = Vector2.ZERO
	_bande_boussole.size = Vector2(480, 44)
	_bande_boussole.position = Vector2(t.x * 0.5 - 240, 10)
	_sauve.size = Vector2.ZERO
	_sauve.position = Vector2(t.x - 132 - _sauve.get_combined_minimum_size().x, 22) if mode_tactile else Vector2(t.x - 40 - _sauve.get_combined_minimum_size().x, 22)
	_boussole.size = Vector2(360, 34)
	_boussole.position = Vector2(t.x * 0.5 - 180, 8)
	_cap.size = Vector2(200, 24)
	_cap.position = Vector2(t.x * 0.5 - 100, 40)
	if mode_tactile:   # le joystick occupe le coin gauche, les boutons le coin droit
		bas_g.position = Vector2(336, t.y - 32 - bas_g.get_combined_minimum_size().y)
		_bloc_munitions.size = Vector2(260, 0)
		_bloc_munitions.position = Vector2(t.x - 472 - 260, t.y - 32 - _bloc_munitions.get_combined_minimum_size().y)
		_fps.position = Vector2(t.x - 330, 104)
	else:
		bas_g.position = Vector2(40, t.y - 96)
		_bloc_munitions.size = Vector2(300, 0)
		_bloc_munitions.position = Vector2(t.x - 340, t.y - 116)
		_fps.position = Vector2(t.x - 340, 64)
	_fps.size = Vector2(300, 50)
	_vitesse.size = Vector2(300, 50)
	_vitesse.position = Vector2(t.x - 340 - (400.0 if mode_tactile else 0.0), t.y - 110)
	_action_panneau.size = Vector2.ZERO
	_action_panneau.position = Vector2(t.x * 0.5 - _action_panneau.get_combined_minimum_size().x * 0.5, t.y * 0.62)
	var lw: float = minf(800.0, t.x - 820.0) if mode_tactile else minf(900.0, t.x - 200.0)
	var lx: float = 360.0 + (t.x - 820.0 - lw) * 0.5 if mode_tactile else t.x * 0.5 - lw * 0.5
	_dialogue_panneau.custom_minimum_size = Vector2(lw, 0)
	_dialogue_panneau.size = Vector2(lw, 0)
	_dialogue_panneau.position = Vector2(lx, t.y * (0.70 if mode_tactile else 0.74))
	_messages.position = Vector2(t.x * 0.5 - 350, 196)   # sous la mini-carte et l'objectif (ne les chevauche plus)
	_aide.position = Vector2(24, t.y - 30)
	_aide.visible = not mode_tactile

func _process(dt: float) -> void:
	_disposer()
	_rouge = maxf(0.0, _rouge - dt * 0.8)
	_voile.color.a = _rouge
	if _t_dialogue > 0.0:
		_t_dialogue -= dt
		if _t_dialogue <= 0.0:
			_dialogue.text = ""
	_dialogue_panneau.visible = _dialogue.text != ""
	if _t_sauve > 0.0:
		_t_sauve -= dt
	_sauve.modulate.a = clampf(_t_sauve / 0.5, 0.0, 1.0)

func _texte_boussole(yaw: float) -> void:
	# yaw = 0 : on regarde vers -Z (nord sur les plans) ; on affiche les points cardinaux autour du cap
	var cap: float = fposmod(rad_to_deg(-yaw), 360.0)
	var points: Array[String] = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
	for k in range(-2, 3):
		var a: float = fposmod(round(cap / 45.0) * 45.0 + float(k) * 45.0, 360.0)
		(_boussole.get_child(k + 2) as Label).text = points[int(a / 45.0) % 8]
	_cap.text = "%d°" % int(cap)

func visible_hud(v: bool) -> void:
	_racine.visible = v

## Mini-carte tournante (le haut = là où regarde Patrick) : 60 m de rayon. Blanc = Patrick, orange = M23,
## clair = habitants, vert = points de sauvegarde.
func _dessiner_carte() -> void:
	var c: Vector2 = Vector2(92, 92)
	var r: float = 90.0
	var echelle: float = r / 60.0
	_carte.draw_circle(c, r, Color(0.06, 0.08, 0.06, 0.62))
	_carte.draw_circle(c, r * 0.5, Color(0.12, 0.16, 0.12, 0.25))
	if monde != null:
		var points: Array = []
		for d in monde.get("drapeaux"):
			points.append([(d as Dictionary)["pos"], T.VERT, 5.0])
		var pop: Population = monde.get("population")
		if pop != null:
			for h in pop.habitants:
				if is_instance_valid(h):
					points.append([h.global_position, Color(0.91, 0.89, 0.84, 0.7), 5.0])
			for so in pop.soldats_vivants():
				if is_instance_valid(so):
					points.append([so.global_position, T.ACCENT, 6.0])
		for pt in points:
			var d3: Vector3 = ((pt[0] as Vector3) - _pos).rotated(Vector3.UP, -_yaw)
			var p2: Vector2 = Vector2(d3.x, d3.z) * echelle
			if p2.length() < r - 8.0:
				_carte.draw_circle(c + p2, float(pt[2]), pt[1] as Color)
	# Patrick : flèche blanche vers le haut
	_carte.draw_colored_polygon(PackedVector2Array([c + Vector2(0, -11), c + Vector2(8, 8), c + Vector2(0, 4), c + Vector2(-8, 8)]), Color.WHITE)
	_carte.draw_arc(c, r, 0, TAU, 72, Color(1, 1, 1, 0.55), 4.0, true)
