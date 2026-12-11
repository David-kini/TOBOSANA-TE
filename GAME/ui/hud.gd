class_name Hud
extends CanvasLayer
## Affichage tête haute : santé, munitions, viseur, boussole, lieu et heure, messages, consigne d'action,
## voile rouge quand on est touché, compteur de vitesse en voiture, images par seconde.

var _sante: ProgressBar
var _sante_txt: Label
var _munitions: Label
var _viseur: Label
var _boussole: Label
var _lieu: Label
var _action: Label
var _messages: VBoxContainer
var _voile: ColorRect
var _fps: Label
var _vitesse: Label
var _dialogue: Label
var _t_dialogue: float = 0.0
var _rouge: float = 0.0
var _aide: Label
var bas_g: VBoxContainer

func _ready() -> void:
	layer = 5
	_voile = ColorRect.new()
	_voile.color = Color(0.6, 0.0, 0.0, 0.0)
	_voile.set_anchors_preset(Control.PRESET_FULL_RECT)
	_voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_voile)
	_viseur = _label("+", 26, Control.PRESET_CENTER)
	_viseur.position -= Vector2(8, 18)
	bas_g = VBoxContainer.new()
	add_child(bas_g)
	_sante_txt = Label.new()
	_sante_txt.add_theme_font_size_override("font_size", 18)
	_ombre(_sante_txt)
	bas_g.add_child(_sante_txt)
	_sante = ProgressBar.new()
	_sante.custom_minimum_size = Vector2(260, 16)
	_sante.show_percentage = false
	_sante.max_value = 100.0
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = Color(0.75, 0.15, 0.12)
	_sante.add_theme_stylebox_override("fill", sb)
	var bg: StyleBoxFlat = StyleBoxFlat.new()
	bg.bg_color = Color(0.0, 0.0, 0.0, 0.45)
	_sante.add_theme_stylebox_override("background", bg)
	bas_g.add_child(_sante)
	_munitions = _label("", 30, Control.PRESET_BOTTOM_RIGHT)
	_munitions.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_munitions.position = Vector2(-300, -70)
	_munitions.size = Vector2(276, 50)
	_vitesse = _label("", 26, Control.PRESET_BOTTOM_RIGHT)
	_vitesse.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_vitesse.position = Vector2(-300, -120)
	_vitesse.size = Vector2(276, 40)
	_boussole = _label("", 20, Control.PRESET_CENTER_TOP)
	_boussole.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_boussole.position = Vector2(-260, 10)
	_boussole.size = Vector2(520, 30)
	_lieu = _label("", 16, Control.PRESET_TOP_LEFT)
	_lieu.position = Vector2(16, 12)
	_fps = _label("", 14, Control.PRESET_TOP_RIGHT)
	_fps.position = Vector2(-190, 10)
	_fps.size = Vector2(180, 24)
	_fps.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_action = _label("", 20, Control.PRESET_CENTER)
	_action.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_action.position = Vector2(-300, 60)
	_action.size = Vector2(600, 30)
	_dialogue = _label("", 20, Control.PRESET_CENTER_BOTTOM)
	_dialogue.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_dialogue.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dialogue.position = Vector2(-420, -180)
	_dialogue.size = Vector2(840, 60)
	_messages = VBoxContainer.new()
	_messages.custom_minimum_size = Vector2(600, 0)
	add_child(_messages)
	_aide = _label("ZQSD marcher · Maj courir · C accroupi · clic tirer · clic droit viser · R recharger · 1/2 armes · E monter / parler · F5 sauver · F8 charger · Échap menu", 13, Control.PRESET_BOTTOM_LEFT)
	_aide.position = Vector2(24, -22)
	_aide.modulate = Color(1, 1, 1, 0.75)

func _ombre(l: Label) -> void:
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 5)

func _label(t: String, taille: int, ancre: int) -> Label:
	var l: Label = Label.new()
	l.text = t
	l.add_theme_font_size_override("font_size", taille)
	_ombre(l)
	l.set_meta("ancre", ancre)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l

func message(t: String, duree: float = 3.5) -> void:
	var l: Label = Label.new()
	l.text = t
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", 20)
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
	_t_dialogue = 5.0

func touche() -> void:
	_rouge = minf(_rouge + 0.35, 0.6)

func maj(j: Joueur, en_vehicule: Vehicule, lieu: String, heure: float, action: String) -> void:
	_sante.value = j.sante
	_sante_txt.text = "Santé %d" % int(ceil(j.sante))
	if en_vehicule != null:
		_munitions.text = ""
		_vitesse.text = "%d km/h" % int(absf(en_vehicule.vitesse) * 3.6)
		_viseur.visible = false
	else:
		_vitesse.text = ""
		_viseur.visible = true
		_munitions.text = "MACHETTE" if j.arme == "machette" else ("AK  %d / %d" % [j.munitions, j.reserve] if j._recharge <= 0.0 else "Rechargement…")
		_viseur.modulate = Color(1, 1, 1, 0.35 if j.vise else 0.9)
	_boussole.text = _texte_boussole(j.yaw if en_vehicule == null else en_vehicule.rotation.y + PI)
	var hh: int = int(heure)
	_lieu.text = "%s\n%02d h %02d" % [lieu, hh, int((heure - float(hh)) * 60.0)]
	_action.text = action
	_fps.text = "%d images/s" % Engine.get_frames_per_second()

## Place les éléments selon la taille réelle de l'écran (les ancres ne marchent pas sous un CanvasLayer sans Control parent).
func _disposer() -> void:
	var t: Vector2 = get_viewport().get_visible_rect().size
	_voile.size = t
	_viseur.position = t * 0.5 - Vector2(8, 18)
	bas_g.position = Vector2(24, t.y - 86)
	_munitions.position = Vector2(t.x - 300, t.y - 70)
	_vitesse.position = Vector2(t.x - 300, t.y - 120)
	_boussole.position = Vector2(t.x * 0.5 - 260, 8)
	_boussole.size = Vector2(520, 50)
	_lieu.position = Vector2(16, 12)
	_fps.position = Vector2(t.x - 190, 10)
	_action.position = Vector2(t.x * 0.5 - 300, t.y * 0.72)
	_dialogue.position = Vector2(t.x * 0.5 - 420, t.y - 180)
	_messages.position = Vector2(t.x * 0.5 - 300, 64)
	_aide.position = Vector2(24, t.y - 22)

func _process(dt: float) -> void:
	_disposer()
	_rouge = maxf(0.0, _rouge - dt * 0.8)
	_voile.color.a = _rouge
	if _t_dialogue > 0.0:
		_t_dialogue -= dt
		if _t_dialogue <= 0.0:
			_dialogue.text = ""

func _texte_boussole(yaw: float) -> String:
	# yaw = 0 : on regarde vers -Z (nord sur les plans) ; on affiche les points cardinaux autour du cap
	var cap: float = fposmod(rad_to_deg(-yaw), 360.0)
	var points: Array[String] = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
	var s: String = ""
	for k in range(-2, 3):
		var a: float = fposmod(round(cap / 45.0) * 45.0 + float(k) * 45.0, 360.0)
		var p: String = points[int(a / 45.0) % 8]
		s += ("[ %s ]" % p) if k == 0 else ("   %s   " % p)
	return s + "\n%d°" % int(cap)

func visible_hud(v: bool) -> void:
	for c in get_children():
		if c is CanvasItem:
			(c as CanvasItem).visible = v
