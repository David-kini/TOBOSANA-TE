class_name ThemeMakila
extends RefCounted
## Charte des menus (maquette Android validée le 15/12) : fond sombre, accent terre rouge, titres Oswald, textes Barlow.
## Toutes les mesures sont pensées pour un écran de 720 px de haut (paysage) : 1600 × 720 sur un téléphone 20:9,
## 1280 × 720 sur un PC 16:9 (la largeur s'adapte).

const FOND: Color = Color("0b0e0c")
const ENCRE: Color = Color("efe9df")
const GRIS: Color = Color("b3ab9e")
const LIGNE: Color = Color(0.937, 0.914, 0.875, 0.16)
const ACCENT: Color = Color("e0602f")
const ACCENT2: Color = Color("f28a5c")
const VERT: Color = Color("9fd18b")
const PANNEAU: Color = Color(0.047, 0.059, 0.051, 0.84)
const IMAGES: String = "res://ASSETS/ui/menus/"
const MARGE: float = 56.0   ## marge gauche/droite des pages

static var _polices: Dictionary = {}
static var _images: Dictionary = {}
static var _theme: Theme = null

# ------------------------------------------------------------------ polices et images
static func police(titre: bool, poids: int = 600) -> Font:
	var cle: String = "%s%d" % ["t" if titre else "x", poids]
	if _polices.has(cle):
		return _polices[cle]
	var f: Font
	if titre:
		var fv: FontVariation = FontVariation.new()
		fv.base_font = load("res://ASSETS/fonts/Oswald-Variable.ttf") as FontFile
		fv.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): poids}
		f = fv
	else:
		f = load("res://ASSETS/fonts/Barlow-SemiBold.ttf" if poids >= 600 else "res://ASSETS/fonts/Barlow-Medium.ttf") as FontFile
	_polices[cle] = f
	return f

static func image(nom: String) -> Texture2D:
	if _images.has(nom):
		return _images[nom]
	var t: Texture2D = null
	if ResourceLoader.exists(IMAGES + nom):
		t = load(IMAGES + nom) as Texture2D
	_images[nom] = t
	return t

## Image d'illustration de chaque carte du jeu (captures réelles).
const IMAGE_CARTE: Dictionary = {"kivunda": "rutshuru.jpg", "mabila": "walikale.jpg", "camps": "camps.jpg", "goma": "goma.jpg",
	"pinga": "pinga.jpg", "sud_kivu": "minova.jpg"}

static func image_carte(id: String) -> Texture2D:
	return image(String(IMAGE_CARTE.get(id, "rutshuru.jpg")))

# ------------------------------------------------------------------ thème Godot
static func boite(fond: Color, bord: Color = Color(0, 0, 0, 0), rayon: int = 8, ep: int = 2, mx: float = 24.0, my: float = 8.0) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = fond
	sb.border_color = bord
	sb.set_border_width_all(ep if bord.a > 0.0 else 0)
	sb.set_corner_radius_all(rayon)
	sb.content_margin_left = mx
	sb.content_margin_right = mx
	sb.content_margin_top = my
	sb.content_margin_bottom = my
	return sb

static func theme() -> Theme:
	if _theme != null:
		return _theme
	var t: Theme = Theme.new()
	t.default_font = police(false, 500)
	t.default_font_size = 24
	t.set_color("font_color", "Label", ENCRE)
	for etat in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color"]:
		t.set_color(etat, "Button", ENCRE)
	t.set_color("font_disabled_color", "Button", Color(GRIS, 0.5))
	t.set_font("font", "Button", police(true, 500))
	t.set_font_size("font_size", "Button", 28)
	t.set_stylebox("normal", "Button", boite(Color(1, 1, 1, 0.05), LIGNE))
	t.set_stylebox("hover", "Button", boite(Color(1, 1, 1, 0.10), Color(ENCRE, 0.45)))
	t.set_stylebox("pressed", "Button", boite(Color(ACCENT, 0.25), ACCENT))
	t.set_stylebox("hover_pressed", "Button", boite(Color(ACCENT, 0.3), ACCENT))
	# focus discret (clavier / manette) ; invisible au doigt, comme dans la maquette
	t.set_stylebox("focus", "Button", StyleBoxEmpty.new() if Partie.tactile_actif() else boite(Color(0, 0, 0, 0), Color(ENCRE, 0.4), 8, 2))
	t.set_stylebox("disabled", "Button", boite(Color(1, 1, 1, 0.02), Color(LIGNE, 0.08)))
	# barres de défilement fines
	t.set_stylebox("scroll", "VScrollBar", boite(Color(1, 1, 1, 0.05), Color(0, 0, 0, 0), 4, 0, 4, 0))
	t.set_stylebox("grabber", "VScrollBar", boite(Color(1, 1, 1, 0.25), Color(0, 0, 0, 0), 4, 0, 4, 0))
	t.set_stylebox("grabber_highlight", "VScrollBar", boite(Color(ACCENT, 0.8), Color(0, 0, 0, 0), 4, 0, 4, 0))
	t.set_stylebox("grabber_pressed", "VScrollBar", boite(ACCENT, Color(0, 0, 0, 0), 4, 0, 4, 0))
	# curseurs
	var piste: StyleBoxFlat = boite(Color(1, 1, 1, 0.14), Color(0, 0, 0, 0), 5, 0, 0, 5)
	var plein: StyleBoxFlat = boite(ACCENT, Color(0, 0, 0, 0), 5, 0, 0, 5)
	t.set_stylebox("slider", "HSlider", piste)
	t.set_stylebox("grabber_area", "HSlider", plein)
	t.set_stylebox("grabber_area_highlight", "HSlider", plein)
	var poignee: GradientTexture2D = GradientTexture2D.new()
	poignee.width = 28
	poignee.height = 28
	poignee.fill = GradientTexture2D.FILL_RADIAL
	poignee.fill_from = Vector2(0.5, 0.5)
	poignee.fill_to = Vector2(1.0, 0.5)
	var g: Gradient = Gradient.new()
	g.set_color(0, ENCRE)
	g.set_offset(1, 0.95)
	g.set_color(1, Color(ENCRE, 0.0))
	g.add_point(0.9, ENCRE)
	poignee.gradient = g
	t.set_icon("grabber", "HSlider", poignee)
	t.set_icon("grabber_highlight", "HSlider", poignee)
	_theme = t
	return t

# ------------------------------------------------------------------ éléments
static func texte(t: String, taille: int = 24, titre: bool = false, couleur: Color = ENCRE, poids: int = 0) -> Label:
	var l: Label = Label.new()
	l.text = t
	l.add_theme_font_override("font", police(titre, poids if poids > 0 else (600 if titre else 500)))
	l.add_theme_font_size_override("font_size", taille)
	l.add_theme_color_override("font_color", couleur)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l

## Petite étiquette en capitales grises (« DIFFICULTÉ », « EMPLACEMENTS »…).
static func etiquette(t: String, couleur: Color = GRIS) -> Label:
	var l: Label = texte(t.to_upper(), 20, false, couleur, 600)
	l.add_theme_constant_override("line_spacing", 0)
	return l

static func bouton(t: String, primaire: bool = false, taille: int = 28) -> Button:
	var b: Button = Button.new()
	b.text = t.to_upper()
	b.custom_minimum_size = Vector2(0, 72)
	b.add_theme_font_size_override("font_size", taille)
	if primaire:
		b.add_theme_stylebox_override("normal", boite(ACCENT, ACCENT))
		b.add_theme_stylebox_override("hover", boite(ACCENT2, ACCENT2))
		b.add_theme_stylebox_override("pressed", boite(ACCENT.darkened(0.15), ACCENT))
		for etat in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
			b.add_theme_color_override(etat, Color("140c08"))
	return b

## Bouton de la colonne de navigation (menu principal, pause) : texte seul, barre d'accent à gauche au survol / focus.
static func bouton_nav(t: String, taille: int = 31) -> Button:
	var b: Button = Button.new()
	b.text = t.to_upper()
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.custom_minimum_size = Vector2(0, 52)
	b.add_theme_font_size_override("font_size", taille)
	b.add_theme_color_override("font_color", Color("d9d2c6"))
	var vide: StyleBoxFlat = boite(Color(0, 0, 0, 0), Color(0, 0, 0, 0), 0, 0, 24, 0)
	vide.border_width_left = 4
	vide.border_color = Color(0, 0, 0, 0)
	var actif: StyleBoxFlat = boite(Color(ACCENT, 0.26), Color(0, 0, 0, 0), 0, 0, 24, 0)
	actif.border_width_left = 4
	actif.border_color = ACCENT
	b.add_theme_stylebox_override("normal", vide)
	b.add_theme_stylebox_override("hover", actif)
	b.add_theme_stylebox_override("focus", actif)
	b.add_theme_stylebox_override("pressed", actif)
	b.add_theme_stylebox_override("disabled", vide)
	return b

static func panneau(mx: float = 24.0, my: float = 20.0) -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	p.add_theme_stylebox_override("panel", boite(PANNEAU, LIGNE, 8, 2, mx, my))
	return p

## Rectangle en dégradé (pour assombrir un côté de l'image de fond).
static func degrade(couleurs: PackedColorArray, positions: PackedFloat32Array, vertical: bool = false) -> TextureRect:
	var g: Gradient = Gradient.new()
	g.colors = couleurs
	g.offsets = positions
	var gt: GradientTexture2D = GradientTexture2D.new()
	gt.gradient = g
	gt.width = 64
	gt.height = 64
	if vertical:
		gt.fill_from = Vector2(0.5, 1.0)
		gt.fill_to = Vector2(0.5, 0.0)
	else:
		gt.fill_from = Vector2(0.0, 0.5)
		gt.fill_to = Vector2(1.0, 0.5)
	var tr: TextureRect = TextureRect.new()
	tr.texture = gt
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return tr

static func photo(tex: Texture2D) -> TextureRect:
	var tr: TextureRect = TextureRect.new()
	tr.texture = tex
	tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	tr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return tr

## Barre de progression fine (santé, stats, chargement).
static func barre(valeur: float, hauteur: float = 8.0, couleur: Color = ACCENT) -> ProgressBar:
	var p: ProgressBar = ProgressBar.new()
	p.show_percentage = false
	p.max_value = 1.0
	p.value = valeur
	p.custom_minimum_size = Vector2(0, hauteur)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("background", boite(Color(1, 1, 1, 0.12), Color(0, 0, 0, 0), 4, 0, 0, 0))
	p.add_theme_stylebox_override("fill", boite(couleur, Color(0, 0, 0, 0), 4, 0, 0, 0))
	return p

## Carte cliquable avec photo, dégradé et textes en bas (chapitres, cartes, personnages).
static func carte(tex: Texture2D, sur_titre: String, titre: String, sous_titre: String, choisie: bool = false, verrou: bool = false, taille_titre: int = 30) -> Button:
	var b: Button = Button.new()
	b.clip_contents = true
	var n: StyleBoxFlat = boite(Color(0.035, 0.043, 0.039, 0.9) if verrou else Color(0, 0, 0, 0.3), ACCENT if choisie else LIGNE, 8, 4 if choisie else 2, 0, 0)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", boite(Color(0, 0, 0, 0.3), ACCENT if choisie else Color(ENCRE, 0.5), 8, 4 if choisie else 2, 0, 0))
	b.add_theme_stylebox_override("pressed", boite(Color(0, 0, 0, 0.3), ACCENT, 8, 4, 0, 0))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new() if Partie.tactile_actif() else boite(Color(0, 0, 0, 0), Color(ENCRE, 0.4), 8, 2, 0, 0))
	var ph: TextureRect = photo(tex)
	ph.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	if verrou:   # comme la maquette : photo en noir et blanc, très atténuée
		ph.material = gris()
		ph.modulate = Color(1, 1, 1, 0.3)
	b.add_child(ph)
	b.add_child(degrade(PackedColorArray([Color(0.024, 0.031, 0.027, 0.97), Color(0.024, 0.031, 0.027, 0.55), Color(0.024, 0.031, 0.027, 0.0)]), PackedFloat32Array([0.0, 0.35, 0.7]), true))
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	v.offset_left = 16
	v.offset_right = -16
	v.offset_bottom = -12
	v.grow_vertical = Control.GROW_DIRECTION_BEGIN
	b.add_child(v)
	if sur_titre != "":
		v.add_child(texte(sur_titre.to_upper(), 21, true, GRIS if verrou else ACCENT2, 500))
	var lt: Label = texte(titre, taille_titre, true)
	lt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lt.add_theme_constant_override("line_spacing", -4)
	v.add_child(lt)
	if sous_titre != "":
		var ls: Label = texte(sous_titre, 20, false, GRIS)
		ls.autowrap_mode = TextServer.AUTOWRAP_WORD
		v.add_child(ls)
	if verrou:
		b.add_child(cadenas())
	return b

## Petit cadenas dessiné (coin haut droit d'une carte verrouillée).
static func cadenas() -> Control:
	var c: Control = Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	c.offset_left = -50
	c.offset_top = 16
	c.offset_right = -16
	c.offset_bottom = 50
	c.draw.connect(func() -> void:
		var col: Color = GRIS
		c.draw_rect(Rect2(5, 15, 24, 18), col, false, 3.0)
		c.draw_arc(Vector2(17, 15), 8, PI, TAU, 16, col, 3.0, true)
		c.draw_circle(Vector2(17, 24), 2.5, col))
	return c

## Petite pastille « Terminé » (coin haut droit d'une carte).
static func termine() -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("panel", boite(Color(0, 0, 0, 0.6), Color(0, 0, 0, 0), 6, 0, 12, 4))
	p.add_child(texte("Terminé", 19, false, Color("cfe6c9"), 500))
	p.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.offset_right = -16
	p.offset_top = 16
	return p

static var _shader_gris: ShaderMaterial = null
## Matériau « noir et blanc » (cartes verrouillées).
static func gris() -> ShaderMaterial:
	if _shader_gris == null:
		var sh: Shader = Shader.new()
		sh.code = "shader_type canvas_item;\nvoid fragment() {\n\tvec4 c = texture(TEXTURE, UV) * COLOR;\n\tfloat g = dot(c.rgb, vec3(0.299, 0.587, 0.114));\n\tCOLOR = vec4(vec3(g), c.a);\n}\n"
		_shader_gris = ShaderMaterial.new()
		_shader_gris.shader = sh
	return _shader_gris

static var _flous: Dictionary = {}
## Version floue d'une image de fond (comme le « blur » de la maquette) : réduite puis agrandie en filtrage linéaire.
static func flou(tex: Texture2D, largeur: int = 160) -> Texture2D:
	if tex == null:
		return null
	var cle: String = "%d_%d" % [tex.get_instance_id(), largeur]
	if _flous.has(cle):
		return _flous[cle]
	var img: Image = tex.get_image()
	if img == null or img.is_empty():
		return tex
	img = img.duplicate()
	if img.is_compressed():
		img.decompress()
	var h: int = maxi(1, int(round(float(largeur) * float(img.get_height()) / float(img.get_width()))))
	img.resize(largeur, h, Image.INTERPOLATE_LANCZOS)
	var t: ImageTexture = ImageTexture.create_from_image(img)
	_flous[cle] = t
	return t

## Interrupteur oui / non.
static func interrupteur(valeur: bool, sur_changement: Callable) -> Button:
	# interrupteur à glissière, comme la maquette (piste 80 × 44, pastille ronde)
	var b: Button = Button.new()
	b.toggle_mode = true
	b.button_pressed = valeur
	b.custom_minimum_size = Vector2(80, 44)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.tooltip_text = "Oui / non"
	for etat in ["normal", "pressed", "hover", "hover_pressed", "focus", "disabled"]:
		b.add_theme_stylebox_override(etat, StyleBoxEmpty.new())
	b.draw.connect(func() -> void:
		var on: bool = b.button_pressed
		var r: Rect2 = Rect2(Vector2(0, (b.size.y - 44.0) * 0.5), Vector2(80, 44))
		b.draw_style_box(boite(ACCENT if on else Color(1, 1, 1, 0.18), Color(ENCRE, 0.6) if b.has_focus() and not Partie.tactile_actif() else Color(0, 0, 0, 0), 22, 2, 0, 0), r)
		b.draw_circle(r.position + Vector2(58.0 if on else 22.0, 22.0), 16.0, Color.WHITE if on else Color("cfc8bc")))
	b.toggled.connect(func(on: bool) -> void:
		b.queue_redraw()
		sur_changement.call(on))
	return b

## Sélecteur « ‹ valeur › ».
static func selecteur(choix: Array, index: int, sur_changement: Callable) -> HBoxContainer:
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	var g: Button = Button.new()
	g.text = "‹"
	g.custom_minimum_size = Vector2(52, 52)
	var l: Label = texte(String(choix[index]).to_upper(), 24, true, ENCRE, 500)
	l.custom_minimum_size = Vector2(260, 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	var d: Button = Button.new()
	d.text = "›"
	d.custom_minimum_size = Vector2(52, 52)
	var etat: Array[int] = [index]
	var changer: Callable = func(pas: int) -> void:
		etat[0] = posmod(etat[0] + pas, choix.size())
		l.text = String(choix[etat[0]]).to_upper()
		sur_changement.call(etat[0])
	g.pressed.connect(changer.bind(-1))
	d.pressed.connect(changer.bind(1))
	h.add_child(g)
	h.add_child(l)
	h.add_child(d)
	return h

## Curseur avec sa valeur affichée.
static func curseur(mini: float, maxi: float, pas: float, valeur: float, sur_changement: Callable, format: String = "%d") -> HBoxContainer:
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 16)
	h.custom_minimum_size = Vector2(380, 0)
	var s: HSlider = HSlider.new()
	s.min_value = mini
	s.max_value = maxi
	s.step = pas
	s.value = valeur
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	s.custom_minimum_size = Vector2(0, 40)
	var l: Label = texte(format % valeur, 22)
	l.custom_minimum_size = Vector2(76, 0)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	s.value_changed.connect(func(v: float) -> void:
		l.text = format % v
		sur_changement.call(v))
	h.add_child(s)
	h.add_child(l)
	return h
