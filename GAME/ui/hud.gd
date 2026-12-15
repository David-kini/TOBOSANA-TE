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

func _ready() -> void:
	layer = 5
	_racine = Control.new()
	_racine.theme = T.theme()
	_racine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_racine)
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
			_viseur.draw_line(c + v * 8.0 + Vector2(1, 1), c + v * 20.0 + Vector2(1, 1), Color(0, 0, 0, 0.6), 4.0)
			_viseur.draw_line(c + v * 8.0, c + v * 20.0, Color.WHITE, 3.0))
	_racine.add_child(_viseur)
	# lieu / mission
	_lieu_panneau = PanelContainer.new()
	_lieu_panneau.add_theme_stylebox_override("panel", T.boite(Color(0.04, 0.05, 0.045, 0.45), Color(0, 0, 0, 0), 8, 0, 16, 8))
	_lieu_panneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_lieu_panneau)
	var lv: VBoxContainer = VBoxContainer.new()
	lv.add_theme_constant_override("separation", 0)
	_lieu_panneau.add_child(lv)
	_lieu_titre = T.texte("", 22, true, T.ACCENT2, 500)
	lv.add_child(_lieu_titre)
	_lieu = T.texte("", 21)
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
	_sante_txt = T.texte("SANTÉ", 20, false, Color("e9e2d6"), 600)
	_ombre(_sante_txt)
	bas_g.add_child(_sante_txt)
	_sante = T.barre(1.0, 12, Color("e9e2d6"))
	_sante.custom_minimum_size = Vector2(300, 12)
	_sante.add_theme_stylebox_override("background", T.boite(Color(0, 0, 0, 0.45), Color(0, 0, 0, 0), 4, 0, 0, 0))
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
	_munitions = T.texte("", 52, true, T.ENCRE, 600)
	_ombre(_munitions)
	mh.add_child(_munitions)
	_reserve = T.texte("", 28, true, Color("d0c8bb"), 500)
	_reserve.size_flags_vertical = Control.SIZE_SHRINK_END
	_ombre(_reserve)
	mh.add_child(_reserve)
	_arme_txt = T.texte("", 20, false, Color("e2dbcf"), 600)
	_arme_txt.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ombre(_arme_txt)
	_bloc_munitions.add_child(_arme_txt)
	_vitesse = T.texte("", 40, true)
	_vitesse.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ombre(_vitesse)
	_racine.add_child(_vitesse)
	_fps = T.texte("", 18, false, Color("e9e2d6"))
	_fps.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_ombre(_fps)
	_racine.add_child(_fps)
	# consigne d'action (« E : parler… »)
	_action_panneau = PanelContainer.new()
	_action_panneau.add_theme_stylebox_override("panel", T.boite(Color(0.04, 0.05, 0.045, 0.6), Color(1, 1, 1, 0.35), 24, 2, 20, 6))
	_action_panneau.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_racine.add_child(_action_panneau)
	_action = T.texte("", 24)
	_action_panneau.add_child(_action)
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
	_aide = T.texte("ZQSD marcher · Maj courir · C accroupi · clic tirer · clic droit viser · R recharger · 1/2 armes · E monter / parler · V caméra · F5 sauver · F8 charger · Échap menu", 18, false, Color(1, 1, 1, 0.75))
	_ombre(_aide)
	_racine.add_child(_aide)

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
			_arme_txt.text = "AK · RECHARGEMENT…" if j._recharge > 0.0 else ("AK · EN VISÉE" if j.vise else "AK")
		_viseur.modulate.a = 0.35 if j.vise else 0.9
		_viseur.queue_redraw()
	_texte_boussole(j.yaw if en_vehicule == null else en_vehicule.rotation.y + PI)
	var hh: int = int(heure)
	if Partie.mission != "":
		_lieu_titre.text = "OBJECTIF"
		_lieu.text = "%s\n%s · %02d h %02d" % [Partie.mission, lieu, hh, int((heure - float(hh)) * 60.0)]
	else:
		_lieu_titre.text = "EXPLORATION LIBRE"
		_lieu.text = "%s · %02d h %02d" % [lieu, hh, int((heure - float(hh)) * 60.0)]
	_action.text = action.trim_prefix("E : ") if mode_tactile else action
	_action_panneau.visible = action != ""
	_fps.text = "%d images/s" % Engine.get_frames_per_second() if Partie.afficher_fps else ""

## Place les éléments selon la taille réelle de l'écran (les ancres ne marchent pas sous un CanvasLayer sans Control parent).
func _disposer() -> void:
	var t: Vector2 = get_viewport().get_visible_rect().size
	_racine.size = t
	_voile.size = t
	_viseur.position = t * 0.5 - Vector2(22, 22)
	_lieu_panneau.position = Vector2(16, 12)
	_lieu_panneau.size = Vector2.ZERO
	_boussole.size = Vector2(360, 34)
	_boussole.position = Vector2(t.x * 0.5 - 180, 8)
	_cap.size = Vector2(200, 24)
	_cap.position = Vector2(t.x * 0.5 - 100, 40)
	if mode_tactile:   # le joystick occupe le coin gauche, les boutons le coin droit
		bas_g.position = Vector2(336, t.y - 64)
		_bloc_munitions.size = Vector2(260, 0)
		_bloc_munitions.position = Vector2(t.x - 472 - 260, t.y - 124)
		_fps.position = Vector2(t.x - 330, 104)
	else:
		bas_g.position = Vector2(40, t.y - 96)
		_bloc_munitions.size = Vector2(300, 0)
		_bloc_munitions.position = Vector2(t.x - 340, t.y - 116)
		_fps.position = Vector2(t.x - 330, 12)
	_fps.size = Vector2(300, 24)
	_vitesse.size = Vector2(300, 50)
	_vitesse.position = Vector2(t.x - 340 - (400.0 if mode_tactile else 0.0), t.y - 110)
	_action_panneau.size = Vector2.ZERO
	_action_panneau.position = Vector2(t.x * 0.5 - _action_panneau.get_combined_minimum_size().x * 0.5, t.y * 0.62)
	var lw: float = minf(800.0, t.x - 820.0) if mode_tactile else minf(900.0, t.x - 200.0)
	var lx: float = 360.0 + (t.x - 820.0 - lw) * 0.5 if mode_tactile else t.x * 0.5 - lw * 0.5
	_dialogue_panneau.custom_minimum_size = Vector2(lw, 0)
	_dialogue_panneau.size = Vector2(lw, 0)
	_dialogue_panneau.position = Vector2(lx, t.y * (0.70 if mode_tactile else 0.74))
	_messages.position = Vector2(t.x * 0.5 - 350, 76)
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
