class_name MenuBase
extends Control
## Base commune du menu principal et du menu pause : une colonne de boutons au centre, pages successives,
## liste des sauvegardes avec vignette, choix de la carte puis du lieu.

var boite: VBoxContainer
var fond: ColorRect
var _pages: Array[Callable] = []   ## pile des pages (bouton « Retour »)

func _construire(couleur_fond: Color) -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	get_viewport().size_changed.connect(_plein_ecran)
	_plein_ecran()
	fond = ColorRect.new()
	fond.color = couleur_fond
	fond.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(fond)
	var scroll: ScrollContainer = ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var centre: CenterContainer = CenterContainer.new()
	centre.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	centre.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.add_child(centre)
	theme = _theme()
	boite = VBoxContainer.new()
	boite.custom_minimum_size = Vector2(640, 0)
	boite.add_theme_constant_override("separation", 8)
	centre.add_child(boite)

static func _style(c: Color, bord: Color) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = c
	sb.border_color = bord
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(4)
	sb.content_margin_left = 14.0
	sb.content_margin_right = 14.0
	return sb

## Thème sobre : boutons vert sombre bien visibles sur fond sombre ou sur le jeu.
static func _theme() -> Theme:
	var t: Theme = Theme.new()
	t.set_stylebox("normal", "Button", _style(Color(0.13, 0.19, 0.15, 0.95), Color(0.35, 0.45, 0.35)))
	t.set_stylebox("hover", "Button", _style(Color(0.22, 0.33, 0.24, 0.98), Color(0.7, 0.8, 0.6)))
	t.set_stylebox("pressed", "Button", _style(Color(0.30, 0.45, 0.30, 1.0), Color(0.8, 0.9, 0.7)))
	t.set_stylebox("focus", "Button", _style(Color(0.0, 0.0, 0.0, 0.0), Color(0.85, 0.75, 0.35)))
	t.set_stylebox("disabled", "Button", _style(Color(0.1, 0.1, 0.1, 0.7), Color(0.25, 0.25, 0.25)))
	t.set_color("font_color", "Button", Color(0.93, 0.93, 0.88))
	t.set_color("font_disabled_color", "Button", Color(0.5, 0.5, 0.5))
	return t

## Sous un CanvasLayer, un Control n'a pas de parent qui lui donne sa taille : on la règle sur celle de l'écran.
func _plein_ecran() -> void:
	if get_parent() is CanvasLayer:
		position = Vector2.ZERO
		size = get_viewport_rect().size

func vider() -> void:
	for c in boite.get_children():
		boite.remove_child(c)
		c.queue_free()

func titre(t: String, taille: int = 30) -> Label:
	var l: Label = Label.new()
	l.text = t
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.add_theme_font_size_override("font_size", taille)
	boite.add_child(l)
	return l

func texte(t: String) -> Label:
	var l: Label = titre(t, 15)
	l.modulate = Color(1, 1, 1, 0.8)
	return l

func bouton(t: String, action: Callable, actif: bool = true) -> Button:
	var b: Button = Button.new()
	b.text = t
	b.custom_minimum_size = Vector2(0, 42)
	b.add_theme_font_size_override("font_size", 18)
	b.disabled = not actif
	b.pressed.connect(action)
	boite.add_child(b)
	return b

## Ouvre une page (fonction qui remplit la boîte) et la met sur la pile.
func page(remplir: Callable) -> void:
	_pages.append(remplir)
	vider()
	remplir.call()

func retour() -> void:
	if _pages.size() > 1:
		_pages.pop_back()
		vider()
		_pages[-1].call()

func bouton_retour() -> void:
	boite.add_child(HSeparator.new())
	bouton("Retour", retour)

# ------------------------------------------------------------------ pages communes
## Liste des sauvegardes (filtre "auto_" = historique des points de sauvegarde).
func page_sauvegardes(filtre: String, titre_page: String) -> void:
	titre(titre_page)
	var l: Array[Dictionary] = Partie.liste(filtre)
	if l.is_empty():
		texte("Aucune sauvegarde pour l'instant.")
	for s in l:
		var ligne: HBoxContainer = HBoxContainer.new()
		ligne.add_theme_constant_override("separation", 10)
		var tex: Texture2D = Partie.vignette(String(s["emplacement"]))
		var img: TextureRect = TextureRect.new()
		img.custom_minimum_size = Vector2(160, 90)
		img.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		img.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		img.texture = tex
		ligne.add_child(img)
		var b: Button = Button.new()
		b.text = "%s\n%s\n%s" % [String(s["nom"]), Partie.nom_carte(String(s["carte"])), _date(String(s["date_texte"]))]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size = Vector2(0, 90)
		b.pressed.connect(_charger.bind(String(s["emplacement"])))
		ligne.add_child(b)
		boite.add_child(ligne)
	bouton_retour()

func _date(d: String) -> String:
	# « 2026-12-11 16:40:12 » -> « 11/12 à 16:40 »
	if d.length() < 16:
		return d
	return "%s/%s à %s" % [d.substr(8, 2), d.substr(5, 2), d.substr(11, 5)]

func _charger(emplacement: String) -> void:
	Partie.charger(emplacement)

## Choix de la carte, puis du lieu (ville, village, marché, hameau…).
func page_cartes() -> void:
	titre("Où aller ?")
	texte("Choisis la carte, puis la ville ou le village.")
	for c in Partie.CARTES:
		bouton(String(c[1]), page.bind(page_lieux.bind(String(c[0]))))
	bouton_retour()

func page_lieux(carte: String) -> void:
	titre(Partie.nom_carte(carte), 24)
	for l in Lieux.de_carte(carte):
		bouton(String(l["nom"]), _aller.bind(carte, String(l["nom"])))
	bouton_retour()

func _aller(carte: String, lieu: String) -> void:
	Partie.aller(carte, lieu)
