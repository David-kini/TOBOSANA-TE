class_name MenuBase
extends Control
## Base commune du menu principal et du menu pause, d'après la maquette Android validée le 15/12 :
## image de fond plein écran, barre du haut (Retour + titre), pages successives (pile), fenêtres par-dessus.
## Pages communes : sauvegardes (charger / sauvegarder / revenir en arrière), missions et cartes, lieux d'une carte,
## personnages, armurerie, paramètres, crédits.
## Mesures prévues pour 720 px de haut : 1600 × 720 (téléphone 20:9) ou 1280 × 720 (PC 16:9).

const T = preload("res://GAME/ui/theme_makila.gd")

var fond: TextureRect
var voile: Control
var ecran: Control              ## racine de la page courante
var boite: VBoxContainer        ## colonne principale de la page courante (navigation, liste…)
var barre: HBoxContainer        ## barre du haut de la page courante (boutons à droite)
var en_jeu: bool = false        ## true dans le menu pause (on peut sauvegarder)
var monde: Node = null          ## la scène Monde (menu pause)
var _pages: Array[Callable] = []
var _fenetre: Control = null
var _sel_sauvegarde: String = ""
var _mode_sauvegarde: String = "charger"
var _sel_carte: String = "kivunda"
var _mode_carte: String = "mission"
var _sel_perso: int = 0
var _sel_arme: int = 0
var _onglet: String = "graph"

func _construire(couleur_fond: Color = ThemeMakila.FOND) -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	get_viewport().size_changed.connect(_plein_ecran)
	_plein_ecran()
	theme = T.theme()
	var base: ColorRect = ColorRect.new()
	base.color = couleur_fond
	base.mouse_filter = Control.MOUSE_FILTER_IGNORE
	base.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(base)
	fond = T.photo(null)
	fond.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(fond)
	voile = Control.new()
	voile.mouse_filter = Control.MOUSE_FILTER_IGNORE
	voile.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(voile)
	ecran = Control.new()
	ecran.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ecran.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(ecran)

## Sous un CanvasLayer, un Control n'a pas de parent qui lui donne sa taille : on la règle sur celle de l'écran.
func _plein_ecran() -> void:
	if get_parent() is CanvasLayer:
		position = Vector2.ZERO
		size = get_viewport_rect().size

# ------------------------------------------------------------------ pages
## Ouvre une page (fonction qui remplit l'écran) et la met sur la pile.
func page(remplir: Callable) -> void:
	_pages.append(remplir)
	rafraichir()

func rafraichir() -> void:
	fermer_fenetre()
	vider()
	if not _pages.is_empty():
		_pages[-1].call()
		_focus_premier(ecran)

func vider() -> void:
	for c in ecran.get_children():
		ecran.remove_child(c)
		c.queue_free()
	boite = null
	barre = null

func retour() -> void:
	if _fenetre != null:
		fermer_fenetre()
		return
	if _pages.size() > 1:
		_pages.pop_back()
		rafraichir()

func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST and is_visible_in_tree():   # bouton Retour d'Android
		retour()

func _focus_premier(n: Node) -> void:
	if not is_inside_tree() or DisplayServer.get_name() == "headless":
		return
	for c in n.get_children():
		if c is Button and (c as Button).focus_mode != Control.FOCUS_NONE and not (c as Button).disabled and (c as Control).is_visible_in_tree():
			var b: Button = c as Button
			(func() -> void:
				if is_instance_valid(b) and b.is_inside_tree():
					b.grab_focus()).call_deferred()
			return
		_focus_premier(c)
		if get_viewport().gui_get_focus_owner() != null:
			return

## Image de fond et voile : "plein" (uniforme), "gauche" (sombre à gauche, image visible à droite), "bas".
func fond_page(tex: Texture2D, style: String = "plein", force: float = 0.74, luminosite: float = 1.0, floue: bool = true) -> void:
	# pages pleines : image floutée derrière les panneaux, comme la maquette (« blur » 2-3 px)
	fond.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	fond.texture = T.flou(tex) if style == "plein" and floue else tex
	fond.modulate = Color(luminosite, luminosite, luminosite)
	for c in voile.get_children():
		voile.remove_child(c)
		c.queue_free()
	var n: Color = Color(0.031, 0.039, 0.035)
	match style:
		"gauche":
			voile.add_child(T.degrade(PackedColorArray([Color(n, 0.97), Color(n, 0.88), Color(n, 0.35), Color(n, 0.55)]), PackedFloat32Array([0.0, 0.34, 0.62, 1.0])))
		"bas":
			voile.add_child(T.degrade(PackedColorArray([Color(n, 0.97), Color(n, 0.55), Color(n, 0.15)]), PackedFloat32Array([0.0, 0.5, 1.0]), true))
		_:
			var r: ColorRect = ColorRect.new()
			r.color = Color(n, minf(force + 0.06, 0.9))   # un peu plus sombre : la maquette met les fonds à 35-40 %
			r.mouse_filter = Control.MOUSE_FILTER_IGNORE
			r.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			voile.add_child(r)

## Page standard : fond, barre du haut (Retour + titre + boutons à droite) ; renvoie la zone de contenu.
func cadre(titre_page: String, tex: Texture2D, force: float = 0.74, retour_visible: bool = true) -> Control:
	fond_page(tex, "plein", force)
	barre = HBoxContainer.new()
	barre.add_theme_constant_override("separation", 20)
	barre.set_anchors_preset(Control.PRESET_TOP_WIDE)
	barre.offset_left = T.MARGE
	barre.offset_right = -T.MARGE
	barre.offset_top = 26
	barre.offset_bottom = 26 + 68
	ecran.add_child(barre)
	if retour_visible and _pages.size() > 1:
		var r: Button = T.bouton("", false, 26)
		r.text = "‹   Retour"
		r.add_theme_font_override("font", T.police(false, 600))
		r.custom_minimum_size = Vector2(0, 64)
		r.pressed.connect(retour)
		barre.add_child(r)
	var lt: Label = T.texte(titre_page.to_upper(), 44, true)
	lt.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	barre.add_child(lt)
	var esp: Control = Control.new()
	esp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	esp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	barre.add_child(esp)
	var zone: Control = Control.new()
	zone.mouse_filter = Control.MOUSE_FILTER_IGNORE
	zone.set_anchors_preset(Control.PRESET_FULL_RECT)
	zone.offset_left = T.MARGE
	zone.offset_right = -T.MARGE
	zone.offset_top = 116
	zone.offset_bottom = -60
	ecran.add_child(zone)
	return zone

## Petite pastille d'information dans la barre du haut.
func pastille(t: String) -> void:
	var p: PanelContainer = PanelContainer.new()
	p.add_theme_stylebox_override("panel", T.boite(Color(0, 0, 0, 0), T.LIGNE, 6, 2, 14, 6))
	p.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	p.add_child(T.texte(t, 21, false, T.GRIS))
	barre.add_child(p)

## Ligne d'aide en bas de l'écran.
func astuce(t: String) -> void:
	var l: Label = T.texte(t, 21, false, T.GRIS)
	l.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	l.offset_left = T.MARGE
	l.offset_right = -T.MARGE
	l.offset_top = -44
	l.offset_bottom = -14
	ecran.add_child(l)

## Groupe de boutons à choix unique (Mission / Exploration libre…).
func segments(choix: Array, actif: int, sur_choix: Callable) -> HBoxContainer:
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 0)
	h.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	for i in choix.size():
		var b: Button = Button.new()
		b.text = String(choix[i]).to_upper()
		b.custom_minimum_size = Vector2(0, 60)
		b.add_theme_font_size_override("font_size", 23)
		var gauche: int = 8 if i == 0 else 0
		var droite: int = 8 if i == choix.size() - 1 else 0
		var sb: StyleBoxFlat = T.boite(T.ACCENT if i == actif else Color(0, 0, 0, 0.3), T.LIGNE, 0, 2, 22, 4)
		sb.corner_radius_top_left = gauche
		sb.corner_radius_bottom_left = gauche
		sb.corner_radius_top_right = droite
		sb.corner_radius_bottom_right = droite
		b.add_theme_stylebox_override("normal", sb)
		b.add_theme_stylebox_override("hover", sb)
		if i == actif:
			b.add_theme_color_override("font_color", Color("140c08"))
			b.add_theme_color_override("font_hover_color", Color("140c08"))
		else:
			b.add_theme_color_override("font_color", T.GRIS)
		b.pressed.connect(sur_choix.bind(i))
		h.add_child(b)
	return h

# ------------------------------------------------------------------ fenêtres (par-dessus la page)
func fenetre(titre_f: String, largeur: float = 940.0) -> VBoxContainer:
	fermer_fenetre()
	_fenetre = Control.new()
	_fenetre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_fenetre)
	var fond_f: ColorRect = ColorRect.new()
	fond_f.color = Color(0.016, 0.02, 0.02, 0.74)
	fond_f.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fenetre.add_child(fond_f)
	var c: CenterContainer = CenterContainer.new()
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fenetre.add_child(c)
	var p: PanelContainer = PanelContainer.new()
	p.add_theme_stylebox_override("panel", T.boite(Color("111512"), T.LIGNE, 12, 2, 36, 30))
	p.custom_minimum_size = Vector2(largeur, 0)
	c.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 16)
	p.add_child(v)
	v.add_child(T.texte(titre_f.to_upper(), 38, true))
	return v

func fermer_fenetre() -> void:
	if _fenetre != null:
		_fenetre.queue_free()
		_fenetre = null

## Boutons en bas à droite d'une fenêtre.
func actions_fenetre(v: VBoxContainer, boutons: Array[Button]) -> void:
	var h: HBoxContainer = HBoxContainer.new()
	h.alignment = BoxContainer.ALIGNMENT_END
	h.add_theme_constant_override("separation", 16)
	for b in boutons:
		h.add_child(b)
	v.add_child(h)
	_focus_premier(h)

## Ligne d'option : libellé (+ détail) à gauche, réglage à droite.
static func ligne(libelle: String, detail: String, reglage: Control) -> HBoxContainer:
	var h: HBoxContainer = HBoxContainer.new()
	h.custom_minimum_size = Vector2(0, 70)
	h.add_theme_constant_override("separation", 20)
	var v: VBoxContainer = VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 0)
	v.add_child(T.texte(libelle, 26, false, T.ENCRE, 600))
	if detail != "":
		var d: Label = T.texte(detail, 20, false, T.GRIS)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(d)
	h.add_child(v)
	reglage.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(reglage)
	return h

func _date(d: String) -> String:
	# « 2026-12-11 16:40:12 » -> « 11/12 à 16:40 »
	if d.length() < 16:
		return d
	return "%s/%s à %s" % [d.substr(8, 2), d.substr(5, 2), d.substr(11, 5)]

func _charger(emplacement: String) -> void:
	Partie.charger(emplacement)

# ------------------------------------------------------------------ sauvegardes
## Charger / Sauvegarder + « Revenir en arrière » (points de sauvegarde automatiques). filtre et titre : compatibilité.
func page_sauvegardes(_filtre: String = "", _titre_page: String = "") -> void:
	var zone: Control = cadre("Charger / Sauvegarder", T.image_carte(Partie.carte), 0.8)
	if en_jeu and monde != null:
		barre.add_child(segments(["Charger", "Sauvegarder"], 1 if _mode_sauvegarde == "sauver" else 0, func(i: int) -> void:
			_mode_sauvegarde = "sauver" if i == 1 else "charger"
			rafraichir()))
	var autos: Array[Dictionary] = Partie.liste("auto_")
	if _sel_sauvegarde == "" or Partie.lire(_sel_sauvegarde).is_empty():
		var tout: Array[Dictionary] = Partie.liste()
		_sel_sauvegarde = "" if tout.is_empty() else String(tout[0]["emplacement"])
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 28)
	h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(h)
	# emplacements
	boite = VBoxContainer.new()
	boite.add_theme_constant_override("separation", 12)
	boite.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	boite.size_flags_stretch_ratio = 1.25
	h.add_child(boite)
	boite.add_child(T.etiquette("Choisir l'emplacement où sauvegarder" if _mode_sauvegarde == "sauver" else "Emplacements"))
	for emp in ["manuel_1", "manuel_2", "manuel_3", "rapide"]:
		boite.add_child(_bouton_emplacement(emp))
	# revenir en arrière
	var p: PanelContainer = T.panneau(24, 20)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	p.add_child(v)
	var tete: HBoxContainer = HBoxContainer.new()
	var lt: Label = T.texte("REVENIR EN ARRIÈRE", 32, true)
	lt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tete.add_child(lt)
	tete.add_child(T.texte("%d points auto" % autos.size(), 21, false, T.GRIS))
	v.add_child(tete)
	var sel_auto: String = _sel_sauvegarde if _sel_sauvegarde.begins_with("auto_") else ("" if autos.is_empty() else String(autos[0]["emplacement"]))
	var apercu: Control = Control.new()
	apercu.custom_minimum_size = Vector2(0, 168)
	apercu.clip_contents = true
	v.add_child(apercu)
	var dsel: Dictionary = Partie.lire(sel_auto) if sel_auto != "" else {}
	var tex: Texture2D = Partie.vignette(sel_auto) if sel_auto != "" else null
	var ph: TextureRect = T.photo(tex if tex != null else T.image_carte(String(dsel.get("carte", Partie.carte))))
	ph.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	apercu.add_child(ph)
	apercu.add_child(T.degrade(PackedColorArray([Color(0, 0, 0, 0.75), Color(0, 0, 0, 0)]), PackedFloat32Array([0.0, 0.5]), true))
	var la: Label = T.texte("Aucun point de sauvegarde pour l'instant." if dsel.is_empty() else "%s · %s" % [String(dsel.get("nom", "")), _date(String(dsel.get("date_texte", "")))], 21)
	la.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	la.offset_left = 14
	la.offset_top = -40
	la.offset_bottom = -8
	apercu.add_child(la)
	# frise des points : le plus ancien à gauche, le plus récent à droite
	var frise: HBoxContainer = HBoxContainer.new()
	frise.add_theme_constant_override("separation", 6)
	frise.custom_minimum_size = Vector2(0, 60)
	v.add_child(frise)
	for k in Partie.AUTO_MAX:
		var i: int = Partie.AUTO_MAX - 1 - k
		var emp: String = "auto_%d" % i
		var existe: bool = i < autos.size() and not Partie.lire(emp).is_empty()
		var b: Button = Button.new()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.size_flags_vertical = Control.SIZE_SHRINK_END
		b.custom_minimum_size = Vector2(0, 24 + 3 * k)
		b.disabled = not existe
		b.tooltip_text = "Point automatique %d" % (k + 1)
		var c: Color = T.ACCENT if emp == sel_auto else Color(1, 1, 1, 0.16 if existe else 0.05)
		b.add_theme_stylebox_override("normal", T.boite(c, Color(0, 0, 0, 0), 3, 0, 0, 0))
		b.add_theme_stylebox_override("hover", T.boite(T.ACCENT2, Color(0, 0, 0, 0), 3, 0, 0, 0))
		b.add_theme_stylebox_override("disabled", T.boite(c, Color(0, 0, 0, 0), 3, 0, 0, 0))
		b.pressed.connect(func() -> void:
			_sel_sauvegarde = emp
			rafraichir())
		frise.add_child(b)
	var bornes: HBoxContainer = HBoxContainer.new()
	var l1: Label = T.texte("plus ancien", 19, false, T.GRIS)
	l1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bornes.add_child(l1)
	bornes.add_child(T.texte("le plus récent", 19, false, T.GRIS))
	v.add_child(bornes)
	var esp: Control = Control.new()
	esp.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(esp)
	var act: HBoxContainer = HBoxContainer.new()
	act.alignment = BoxContainer.ALIGNMENT_END
	act.add_theme_constant_override("separation", 14)
	v.add_child(act)
	var sup: Button = T.bouton("Supprimer", false, 26)
	sup.disabled = _sel_sauvegarde == ""
	sup.pressed.connect(func() -> void:
		var vf: VBoxContainer = fenetre("Supprimer cette sauvegarde ?", 760)
		vf.add_child(T.texte("« %s » sera effacée. On ne peut pas revenir en arrière." % String(Partie.lire(_sel_sauvegarde).get("nom", _sel_sauvegarde)), 24, false, Color("d5cec2")))
		var non: Button = T.bouton("Annuler")
		non.pressed.connect(fermer_fenetre)
		var oui: Button = T.bouton("Supprimer", true)
		oui.pressed.connect(func() -> void:
			Partie.effacer(_sel_sauvegarde)
			_sel_sauvegarde = ""
			rafraichir())
		actions_fenetre(vf, [non, oui]))
	act.add_child(sup)
	var ch: Button = T.bouton("Charger", true, 26)
	ch.disabled = _sel_sauvegarde == ""
	ch.pressed.connect(func() -> void: _charger(_sel_sauvegarde))
	act.add_child(ch)

func _bouton_emplacement(emp: String) -> Button:
	var d: Dictionary = Partie.lire(emp)
	var b: Button = Button.new()
	b.custom_minimum_size = Vector2(0, 112)
	var choisi: bool = emp == _sel_sauvegarde
	b.add_theme_stylebox_override("normal", T.boite(Color(T.ACCENT, 0.1) if choisi else Color(0, 0, 0, 0.3), T.ACCENT if choisi else T.LIGNE, 8, 2, 10, 10))
	b.add_theme_stylebox_override("hover", T.boite(Color(1, 1, 1, 0.06), Color(T.ENCRE, 0.45), 8, 2, 10, 10))
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 20)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	h.offset_left = 10
	h.offset_top = 10
	h.offset_right = -18
	h.offset_bottom = -10
	b.add_child(h)
	var nom_place: String = {"manuel_1": "Manuelle 1", "manuel_2": "Manuelle 2", "manuel_3": "Manuelle 3", "rapide": "Sauvegarde rapide"}[emp]
	if d.is_empty():
		var vide: PanelContainer = PanelContainer.new()
		vide.custom_minimum_size = Vector2(172, 0)
		vide.add_theme_stylebox_override("panel", T.boite(Color(0, 0, 0, 0), T.LIGNE, 4, 2, 0, 0))
		var plus: Label = T.texte("+", 36, false, T.GRIS)
		plus.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		plus.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		vide.add_child(plus)
		vide.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(vide)
	else:
		var tex: Texture2D = Partie.vignette(emp)
		var ph: TextureRect = T.photo(tex if tex != null else T.image_carte(String(d.get("carte", ""))))
		ph.custom_minimum_size = Vector2(172, 0)
		h.add_child(ph)
	var v: VBoxContainer = VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(v)
	var titre_e: String = nom_place if d.is_empty() or String(d.get("nom", "")) == nom_place else "%s · %s" % [nom_place, String(d.get("nom", ""))]
	var lt: Label = T.texte(titre_e, 28, true, T.ENCRE, 500)
	lt.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	v.add_child(lt)
	var sous: String = ("Sauvegarde rapide : touche F5" if emp == "rapide" else "Emplacement libre") if d.is_empty() else Partie.nom_court(String(d.get("carte", "")))
	v.add_child(T.texte(sous, 21, false, T.GRIS))
	if not d.is_empty():
		var ld: Label = T.texte(_date(String(d.get("date_texte", ""))), 20, false, T.GRIS)
		ld.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(ld)
	var sauver: bool = _mode_sauvegarde == "sauver" and en_jeu and emp.begins_with("manuel_")
	b.disabled = (d.is_empty() and not sauver) or (_mode_sauvegarde == "sauver" and not sauver)
	b.pressed.connect(func() -> void:
		if sauver and monde != null:
			monde.call("sauvegarder", emp, "Sauvegarde manuelle")
		_sel_sauvegarde = emp
		rafraichir())
	return b

# ------------------------------------------------------------------ missions et cartes
const INFOS_CARTES: Dictionary = {
	"kivunda": ["Zone 1", "Rutshuru · Kivunda", "Village, cité, rivière"],
	"mabila": ["Zone 2", "Forêts de Walikale · Buleusa", "Forêt de combat, route, poste"],
	"camps": ["Zone 3", "Camps à l'ouest de Goma", "Déplacés, abris, collines"],
	"goma": ["Zone 4", "Goma", "Ville, mairie, hôpital"],
	"pinga": ["Zone 5", "Hauteurs de Pinga", "Forêt dense, villages"],
	"sud_kivu": ["Zone 6", "Minova · rive du lac Kivu", "Lac, bateaux, route de Sake"],
}

## Étapes de la campagne (campagne.json) qui se jouent sur une carte du monde.
static func missions_de(carte_monde: String) -> Array:
	var out: Array = []
	for st in Campaign.steps:
		if Partie.carte_monde(String(st["carte"])) == carte_monde:
			out.append(st)
	return out

func page_cartes() -> void:
	var zone: Control = cadre("Missions et cartes", T.image_carte(_sel_carte), 0.78)
	barre.add_child(segments(["Mission", "Exploration libre"], 1 if _mode_carte == "libre" else 0, func(i: int) -> void:
		_mode_carte = "libre" if i == 1 else "mission"
		rafraichir()))
	var jouer: Button = T.bouton("Jouer", true, 26)
	jouer.custom_minimum_size = Vector2(150, 64)
	jouer.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	jouer.pressed.connect(_jouer_carte)
	barre.add_child(jouer)
	var g: GridContainer = GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 16)
	g.add_theme_constant_override("v_separation", 16)
	g.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(g)
	for c in Partie.CARTES:
		var id: String = String(c[0])
		var inf: Array = INFOS_CARTES.get(id, ["", id, ""])
		var n: int = missions_de(id).size()
		var hors_demo: bool = Partie.demo() and id != Partie.CARTE_DEMO
		var b: Button = T.carte(T.image_carte(id), String(inf[0]), String(inf[1]), "Version complète seulement" if hors_demo else "%s · %d missions" % [String(inf[2]), n], id == _sel_carte, hors_demo)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.size_flags_vertical = Control.SIZE_EXPAND_FILL
		b.disabled = hors_demo
		b.pressed.connect(func() -> void:
			if _sel_carte == id:
				_jouer_carte()
				return
			_sel_carte = id
			rafraichir())
		g.add_child(b)
	astuce("Mission : jouer la première mission de cette carte.    Exploration libre : choisir la ville ou le village, sans scénario.")

func _jouer_carte() -> void:
	if _mode_carte == "libre":
		page(page_lieux.bind(_sel_carte))
		return
	if Partie.demo():
		_sel_carte = Partie.CARTE_DEMO
	var m: Array = missions_de(_sel_carte)
	if m.is_empty():
		Partie.aller(_sel_carte)
	else:
		var st: Dictionary = m[0]
		Partie.aller(_sel_carte, "", String(st["titre"]), String(st["chapitre"]))

## Compatibilité : choisir la carte (ouvre la page Missions et cartes en exploration libre).
func page_cartes_libre() -> void:
	_mode_carte = "libre"
	page_cartes()

func page_lieux(carte: String) -> void:
	var zone: Control = cadre(Partie.nom_court(carte), T.image_carte(carte), 0.8)
	pastille("Exploration libre")
	var s: ScrollContainer = ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(s)
	var g: GridContainer = GridContainer.new()
	g.columns = 3
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 14)
	s.add_child(g)
	var b0: Button = T.bouton("Entrée de la carte", true, 24)
	b0.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b0.pressed.connect(func() -> void: Partie.aller(carte, ""))
	g.add_child(b0)
	for l in Lieux.de_carte(carte):
		var nom: String = String(l["nom"])
		if nom == "Entrée de la carte":
			continue
		var b: Button = T.bouton(nom, false, 24)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.clip_text = true
		b.pressed.connect(func() -> void: Partie.aller(carte, nom))
		g.add_child(b)
	astuce("Choisissez où Patrick arrive. Les habitants et les combattants apparaissent autour de lui.")

# ------------------------------------------------------------------ personnages
const PERSONNAGES: Array[Array] = [
	["patrick_carte.jpg", "Patrick Mbuyi", "Héros", "Né en 1992 à Kivunda, territoire de Rutshuru. Civil quand le M23 attaque son village en 2012, il se bat pour défendre les siens, puis rejoint les FARDC.", [80, 70, 60]],
	["makwala.jpg", "Makwala", "Sergent", "Chef du groupe. Calme sous le feu, il donne les ordres de mouvement et de couverture.", [70, 85, 65]],
	["chafu.jpg", "Chafu", "Mitrailleur", "Porte la mitrailleuse. Il fixe l'ennemi pendant que les autres contournent.", [90, 40, 55]],
	["lemba.jpg", "Lemba", "Radio", "Garde le contact avec l'état-major et appelle les renforts.", [50, 60, 70]],
	["lubuaku.jpg", "Lubuaku", "Éclaireur", "Connaît les sentiers de la forêt. Part devant et repère les positions ennemies.", [60, 75, 95]],
	["ebembe.jpg", "Ebembe", "Infirmier", "Soigne les blessés, soldats comme civils. Le relever en priorité.", [45, 55, 70]],
	["zobalazo.jpg", "Zobalazo", "Recrue", "Le plus jeune du groupe. Courageux, mais il manque encore d'expérience.", [55, 45, 80]],
	["joel.jpg", "Joel", "Soldat FARDC", "Ami de Patrick depuis l'engagement de 2013. Il l'a formé à son arrivée dans l'armée.", [70, 70, 70]],
]

## Famille de Patrick (projet.txt / récit du 11/12) et habitants : portraits tirés des planches des PNJ v2.
const FAMILLE: Array[Array] = [
	["famille_emmanuel.jpg", "Emmanuel", "Père", "Le père de Patrick. Il tenait un cahier où il notait la vie du village. Tué lors de l'attaque de Kivunda en 2012.", []],
	["famille_marie.jpg", "Marie", "Mère", "Fuit avec le petit frère vers les camps à l'ouest de Goma, puis vers Minova.", []],
	["famille_jeannette.jpg", "Jeannette", "Sœur", "Emmenée par les assaillants en 2012. Patrick n'a jamais cessé de la chercher.", []],
	["famille_soeur.jpg", "Deuxième sœur", "Sœur", "Emmenée avec Jeannette le jour de l'attaque.", []],
	["famille_frere.jpg", "Petit frère", "Frère", "Né vers 2008. Il grandit dans les camps de déplacés avec sa mère.", []],
]
const CIVILS: Array[Array] = [
	["civil_medecin.jpg", "Médecin", "Hôpital", "Soigne les blessés à l'hôpital de la ville. À protéger pendant les combats.", []],
	["civil_avocat.jpg", "Avocat", "Ville", "Habitant de la cité. Il connaît les rues et les familles.", []],
	["civil_garcon.jpg", "Garçon", "Enfant", "Les enfants fuient et se cachent dès les premiers tirs.", []],
	["civil_fille.jpg", "Fille", "Enfant", "Les enfants fuient et se cachent dès les premiers tirs.", []],
	["civil_homme.jpg", "Homme", "Habitant", "Cultivateur ou ouvrier du village.", []],
	["civil_femme.jpg", "Femme", "Habitante", "Vendeuse au marché du village.", []],
	["civil_grand_pere.jpg", "Grand-père", "Ancien", "Marche lentement : il faut l'attendre pendant une évacuation.", []],
	["civil_grand_mere.jpg", "Grand-mère", "Ancienne", "Marche lentement : il faut l'attendre pendant une évacuation.", []],
]
var _groupe_perso: int = 0

func page_personnages() -> void:
	var zone: Control = cadre("Personnages", T.image("camps.jpg"), 0.78)
	barre.add_child(segments(["Patrick et ses compagnons", "Famille", "Civils"], _groupe_perso, func(i: int) -> void:
		_groupe_perso = i
		_sel_perso = 0
		rafraichir()))
	var liste: Array = [PERSONNAGES, FAMILLE, CIVILS][_groupe_perso]
	_sel_perso = clampi(_sel_perso, 0, liste.size() - 1)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 20)
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(v)
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 12)
	h.custom_minimum_size = Vector2(0, 264)
	v.add_child(h)
	for i in liste.size():
		var p: Array = liste[i]
		var b: Button = T.carte(T.image(String(p[0])), "", String(p[1]), String(p[2]).to_upper(), i == _sel_perso, false, 27)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(func() -> void:
			_sel_perso = i
			rafraichir())
		h.add_child(b)
	var p: Array = liste[_sel_perso]
	var fiche: PanelContainer = T.panneau(24, 18)
	v.add_child(fiche)
	var fh: HBoxContainer = HBoxContainer.new()
	fh.add_theme_constant_override("separation", 32)
	fiche.add_child(fh)
	var fv: VBoxContainer = VBoxContainer.new()
	fv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	fv.size_flags_stretch_ratio = 1.3
	fv.add_theme_constant_override("separation", 2)
	fh.add_child(fv)
	fv.add_child(T.etiquette(String(p[2])))
	fv.add_child(T.texte(String(p[1]).to_upper(), 40, true))
	var d: Label = T.texte(String(p[3]), 24, false, Color("d5cec2"))
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	fv.add_child(d)
	if not (p[4] as Array).is_empty():
		fh.add_child(_stats(["Combat", "Sang-froid", "Endurance"], p[4] as Array, 1))

func _stats(noms: Array, valeurs: Array, colonnes: int) -> GridContainer:
	var g: GridContainer = GridContainer.new()
	g.columns = colonnes * 2
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	g.add_theme_constant_override("h_separation", 18)
	g.add_theme_constant_override("v_separation", 10)
	for i in noms.size():
		var l: Label = T.texte(String(noms[i]), 22, false, T.GRIS)
		l.custom_minimum_size = Vector2(150, 0)
		g.add_child(l)
		var b: ProgressBar = T.barre(float(valeurs[i]) / 100.0, 10)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		g.add_child(b)
	return g

# ------------------------------------------------------------------ armurerie
## [id, nom, type, image, description, stats, dans le jeu]
const ARMES: Array[Array] = [
	["ak", "AK", "Fusil d'assaut", "ak.png", "30 coups · tir au coup par coup ou en rafale. Arme principale de Patrick.", [72, 55, 80, 70], true],
	["ak_simple", "AK simple", "Fusil d'assaut", "fusil.png", "Ramassé sur le terrain. Pas encore dans le jeu.", [68, 48, 78, 65], false],
	["machette", "Machette", "Corps à corps", "machette.jpg", "Silencieuse · la première arme de Patrick, celle du village.", [85, 90, 40, 8], true],
	["hache", "Hache", "Corps à corps", "hache.png", "Lente mais puissante. Pas encore dans le jeu.", [95, 80, 25, 8], false],
]

func page_armurerie() -> void:
	var zone: Control = cadre("Armurerie", T.image("walikale.jpg"), 0.8)
	var dispo: int = 0
	for a in ARMES:
		if bool(a[6]):
			dispo += 1
	pastille("%d armes dans le jeu" % dispo)
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 28)
	h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(h)
	boite = VBoxContainer.new()
	boite.custom_minimum_size = Vector2(360, 0)
	boite.add_theme_constant_override("separation", 10)
	h.add_child(boite)
	var groupe: String = ""
	for i in ARMES.size():
		var a: Array = ARMES[i]
		var g: String = "Armes à feu" if String(a[2]) == "Fusil d'assaut" else "Corps à corps"
		if g != groupe:
			groupe = g
			boite.add_child(T.etiquette(g))
		var b: Button = Button.new()
		b.custom_minimum_size = Vector2(0, 68)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var equipee: bool = String(a[0]) == Partie.arme_depart
		b.text = String(a[1]).to_upper()
		var tag: String = "En main" if equipee else ("" if bool(a[6]) else "Bientôt")
		if tag != "":   # petite étiquette alignée à droite, comme « Principale » dans la maquette
			var lt: Label = T.texte(tag, 20, false, T.GRIS)
			lt.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
			lt.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
			lt.offset_right = -18
			lt.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			lt.mouse_filter = Control.MOUSE_FILTER_IGNORE
			b.add_child(lt)
		b.add_theme_stylebox_override("normal", T.boite(Color(T.ACCENT, 0.12) if i == _sel_arme else Color(0, 0, 0, 0.3), T.ACCENT if i == _sel_arme else T.LIGNE, 8, 2, 20, 4))
		if not bool(a[6]):
			b.add_theme_color_override("font_color", T.GRIS)
		b.pressed.connect(func() -> void:
			_sel_arme = i
			rafraichir())
		boite.add_child(b)
	var a: Array = ARMES[_sel_arme]
	var p: PanelContainer = T.panneau(28, 20)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	p.add_child(v)
	var tete: HBoxContainer = HBoxContainer.new()
	v.add_child(tete)
	var tv: VBoxContainer = VBoxContainer.new()
	tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tv.add_theme_constant_override("separation", 0)
	tete.add_child(tv)
	tv.add_child(T.etiquette(String(a[2])))
	tv.add_child(T.texte(String(a[1]).to_upper(), 44, true))
	var eq: Button = T.bouton("En main" if String(a[0]) == Partie.arme_depart else "Équiper", true, 26)
	eq.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	eq.disabled = not bool(a[6]) or String(a[0]) == Partie.arme_depart
	eq.pressed.connect(func() -> void:
		Partie.arme_depart = String(a[0])
		Partie.ecrire_options()
		if en_jeu and monde != null and monde.get("joueur") != null:
			(monde.get("joueur") as Node).call("choisir_arme", String(a[0]))
		rafraichir())
	tete.add_child(eq)
	var im: TextureRect = TextureRect.new()
	im.texture = T.image(String(a[3]))
	im.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	im.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	im.size_flags_vertical = Control.SIZE_EXPAND_FILL
	im.custom_minimum_size = Vector2(0, 150)
	if not bool(a[6]):
		im.modulate = Color(1, 1, 1, 0.45)
	v.add_child(im)
	var d: Label = T.texte(String(a[4]), 23, false, T.GRIS)
	d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(d)
	v.add_child(_stats(["Dégâts", "Maniabilité", "Cadence", "Portée"], a[5] as Array, 2))

# ------------------------------------------------------------------ paramètres
const ONGLETS: Array[Array] = [["graph", "Graphismes"], ["ctrl", "Contrôles"], ["touches", "Touches (PC)"], ["audio", "Audio"], ["acc", "Accessibilité"], ["langue", "Langue"]]
var _capture_touche: String = ""   ## action dont on attend la nouvelle touche (Paramètres > Touches)
var _bouton_capture: Button = null

## Attente d'une touche : la prochaine touche ou le prochain clic devient la touche de l'action. Échap annule.
func _input(e: InputEvent) -> void:
	if _capture_touche == "" or not is_visible_in_tree():
		return
	var code: String = ""
	if e is InputEventKey and e.pressed and not e.echo:
		var k: Key = (e as InputEventKey).physical_keycode
		if k == KEY_NONE:
			k = (e as InputEventKey).keycode
		if k == KEY_ESCAPE:
			_capture_touche = ""
			get_viewport().set_input_as_handled()
			rafraichir()
			return
		code = "k:%d" % k
	elif e is InputEventMouseButton and e.pressed:
		var b: MouseButton = (e as InputEventMouseButton).button_index
		if b in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_LEFT, MOUSE_BUTTON_WHEEL_RIGHT]:
			return
		code = "m:%d" % b
	if code == "":
		return
	get_viewport().set_input_as_handled()
	Partie.changer_touche(_capture_touche, code)
	_capture_touche = ""
	rafraichir()

func page_parametres() -> void:
	var zone: Control = cadre("Paramètres", T.image("foret.jpg"), 0.8)
	pastille("Enregistré automatiquement")
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 28)
	h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(h)
	boite = VBoxContainer.new()
	boite.custom_minimum_size = Vector2(300, 0)
	boite.add_theme_constant_override("separation", 6)
	h.add_child(boite)
	for o in ONGLETS:
		var id: String = String(o[0])
		if id == "touches" and OS.has_feature("android"):
			continue
		var b: Button = T.bouton_nav(String(o[1]), 28)
		b.custom_minimum_size = Vector2(0, 68)
		if id == _onglet:
			b.add_theme_stylebox_override("normal", b.get_theme_stylebox("focus"))
			b.add_theme_color_override("font_color", Color.WHITE)
		b.pressed.connect(func() -> void:
			_onglet = id
			rafraichir())
		boite.add_child(b)
	var p: PanelContainer = T.panneau(28, 6)
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(p)
	var s: ScrollContainer = ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	p.add_child(s)
	var v: VBoxContainer = VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 0)
	s.add_child(v)
	var ok: Callable = func() -> void: Partie.ecrire_options()
	match _onglet:
		"graph":
			var versions: HBoxContainer = HBoxContainer.new()
			versions.add_theme_constant_override("separation", 12)
			versions.custom_minimum_size = Vector2(0, 104)
			v.add_child(versions)
			var android: bool = OS.has_feature("android")
			for ver in Partie.VERSIONS:
				var prof: String = String(ver[2])
				var b: Button = Button.new()
				b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
				b.custom_minimum_size = Vector2(0, 88)
				b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
				b.disabled = android and prof.begins_with("PC")
				var choisi: bool = prof == Partie.profil
				b.add_theme_stylebox_override("normal", T.boite(Color(T.ACCENT, 0.12) if choisi else Color(0, 0, 0, 0.2), T.ACCENT if choisi else T.LIGNE, 8, 2, 14, 8))
				var bv: VBoxContainer = VBoxContainer.new()
				bv.mouse_filter = Control.MOUSE_FILTER_IGNORE
				bv.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
				bv.offset_left = 16
				bv.offset_top = 10
				bv.add_theme_constant_override("separation", 0)
				b.add_child(bv)
				bv.add_child(T.texte(String(ver[0]).to_upper(), 26, true, T.ENCRE if not b.disabled else T.GRIS))
				var dl: Label = T.texte("Ordinateur seulement" if b.disabled else String(ver[1]), 19, false, T.GRIS)
				dl.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
				dl.custom_minimum_size = Vector2(10, 0)
				dl.size_flags_horizontal = Control.SIZE_FILL
				bv.offset_right = -10
				bv.add_child(dl)
				b.pressed.connect(func() -> void:
					Partie.profil = prof
					Partie.ecrire_options()
					rafraichir())
				versions.add_child(b)
			var noms: Array = []
			var idx: int = 0
			for i in Partie.PROFILS.size():
				noms.append(String(Partie.PROFILS[i][1]))
				if String(Partie.PROFILS[i][0]) == Partie.profil:
					idx = i
			v.add_child(ligne("Profil détaillé", "S'applique à la prochaine carte chargée", T.selecteur(noms, idx, func(i: int) -> void:
				Partie.profil = String(Partie.PROFILS[i][0])
				ok.call())))
			var heures: Array[float] = [7.25, 10.5, 14.0, 17.5, 19.0, 22.0]
			var hn: Array = []
			var hi: int = 1
			for i in heures.size():
				hn.append("%d h %02d" % [int(heures[i]), int((heures[i] - floorf(heures[i])) * 60.0)])
				if absf(heures[i] - Partie.heure) < 0.1:
					hi = i
			v.add_child(ligne("Heure d'arrivée sur une carte", "", T.selecteur(hn, hi, func(i: int) -> void:
				Partie.heure = heures[i]
				ok.call())))
			v.add_child(ligne("Habitants autour de Patrick", "Moins = plus fluide", T.curseur(0, 30, 2, Partie.nb_habitants, func(x: float) -> void:
				Partie.nb_habitants = int(x)
				ok.call())))
			v.add_child(ligne("Afficher les images par seconde", "", T.interrupteur(Partie.afficher_fps, func(on: bool) -> void:
				Partie.afficher_fps = on
				ok.call())))
		"ctrl":
			var tc: Array[String] = ["auto", "oui", "non"]
			v.add_child(ligne("Commandes tactiles à l'écran", "Automatique : seulement sur un écran tactile", T.selecteur(["Automatique", "Toujours", "Jamais"], maxi(0, tc.find(Partie.tactile)), func(i: int) -> void:
				Partie.tactile = tc[i]
				ok.call())))
			v.add_child(ligne("Joystick", "Flottant : il apparaît là où le pouce se pose", T.selecteur(["Flottant", "Fixe"], 1 if Partie.joystick == "fixe" else 0, func(i: int) -> void:
				Partie.joystick = "fixe" if i == 1 else "flottant"
				ok.call())))
			v.add_child(ligne("Sensibilité du regard (doigt)", "", T.curseur(0.3, 2.5, 0.1, Partie.sens_tactile, func(x: float) -> void:
				Partie.sens_tactile = x
				ok.call(), "%.1f")))
			v.add_child(ligne("Sensibilité de la souris", "", T.curseur(0.3, 2.5, 0.1, Partie.sensibilite, func(x: float) -> void:
				Partie.sensibilite = x
				ok.call(), "%.1f")))
			v.add_child(ligne("Caméra", "Aussi avec la touche " + Partie.nom_touche(Partie.touche("camera")), T.selecteur(["1re personne", "3e personne (épaule)"], 1 if Partie.vue == "tps" else 0, func(i: int) -> void:
				Partie.vue = "tps" if i == 1 else "fps"
				ok.call()
				if en_jeu and monde != null and monde.get("joueur") != null:
					(monde.get("joueur") as Node).call("regler_vue", i == 1))))
			v.add_child(ligne("Vibrations", "Quand Patrick est touché (téléphone)", T.interrupteur(Partie.vibrations, func(on: bool) -> void:
				Partie.vibrations = on
				ok.call())))
			v.add_child(ligne("Aide à la visée", "Réglage enregistré, effet à venir", T.interrupteur(Partie.aide_visee, func(on: bool) -> void:
				Partie.aide_visee = on
				ok.call())))
		"audio":
			for o in [["vol_general", "Volume général", ""], ["vol_musique", "Musique", "La musique arrive plus tard"], ["vol_effets", "Effets et armes", ""], ["vol_voix", "Voix", "Les voix arrivent plus tard"]]:
				var k: String = String(o[0])
				v.add_child(ligne(String(o[1]), String(o[2]), T.curseur(0, 100, 5, float(Partie.get(k)), func(x: float) -> void:
					Partie.set(k, x)
					ok.call())))
		"acc":
			v.add_child(ligne("Sous-titres", "", T.interrupteur(Partie.sous_titres, func(on: bool) -> void:
				Partie.sous_titres = on
				ok.call())))
			v.add_child(ligne("Taille des sous-titres", "", T.selecteur(["Petite", "Normale", "Grande"], Partie.taille_sous_titres, func(i: int) -> void:
				Partie.taille_sous_titres = i
				ok.call())))
			v.add_child(ligne("Indicateur visuel des tirs", "Montre d'où viennent les coups de feu (à venir)", T.interrupteur(Partie.indicateur_tirs, func(on: bool) -> void:
				Partie.indicateur_tirs = on
				ok.call())))
			v.add_child(ligne("Retour en arrière", "12 points de sauvegarde automatiques", T.interrupteur(Partie.retour_arriere, func(on: bool) -> void:
				Partie.retour_arriere = on
				ok.call())))
		"touches":
			var haut: HBoxContainer = HBoxContainer.new()
			haut.custom_minimum_size = Vector2(0, 70)
			var aide: Label = T.texte("Touchez une action, puis appuyez sur la nouvelle touche (ou un bouton de la souris). Échap annule.", 20, false, T.GRIS)
			aide.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			aide.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			haut.add_child(aide)
			var defaut: Button = T.bouton("Touches par défaut", false, 22)
			defaut.custom_minimum_size = Vector2(0, 56)
			defaut.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			defaut.pressed.connect(func() -> void:
				_capture_touche = ""
				Partie.touches_par_defaut()
				rafraichir())
			haut.add_child(defaut)
			v.add_child(haut)
			for t in Partie.TOUCHES:
				var id_t: String = String(t[0])
				var bt: Button = Button.new()
				bt.custom_minimum_size = Vector2(240, 54)
				bt.add_theme_font_size_override("font_size", 24)
				var change: bool = Partie.touche(id_t) != Partie.touche_defaut(id_t)
				bt.text = "Appuyez sur une touche…" if _capture_touche == id_t else Partie.nom_touche(Partie.touche(id_t))
				if _capture_touche == id_t:
					bt.add_theme_stylebox_override("normal", T.boite(Color(T.ACCENT, 0.25), T.ACCENT))
				bt.pressed.connect(func() -> void:
					_capture_touche = id_t
					rafraichir.call_deferred())
				v.add_child(ligne(String(t[1]), "Modifiée (par défaut : %s)" % Partie.nom_touche(Partie.touche_defaut(id_t)) if change else "", bt))
		"langue":
			v.add_child(ligne("Langue des menus", "", T.selecteur(["Français"], 0, func(_i: int) -> void: pass)))
			v.add_child(ligne("Langue des sous-titres", "", T.selecteur(["Français"], 0, func(_i: int) -> void: pass)))
			v.add_child(ligne("Voix des personnages", "Lingala et swahili sous-titrés : à venir avec les dialogues", T.selecteur(["Langues d'origine"], 0, func(_i: int) -> void: pass)))

# ------------------------------------------------------------------ crédits
func page_credits() -> void:
	cadre("Crédits", T.image("minova.jpg"), 0.0)
	fond_page(T.image("minova.jpg"), "gauche", 0.0, 0.55)
	var marque: VBoxContainer = _marque(52)
	marque.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	marque.offset_left = T.MARGE
	marque.offset_top = -170
	marque.offset_bottom = -50
	ecran.add_child(marque)
	marque.add_child(T.texte("POUR CELLES ET CEUX DE L'EST", 20, false, T.GRIS, 600))
	var clip: Control = Control.new()
	clip.clip_contents = true
	clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip.set_anchors_preset(Control.PRESET_FULL_RECT)
	clip.anchor_left = 0.4
	clip.offset_top = 110
	clip.offset_bottom = -20
	ecran.add_child(clip)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.set_anchors_preset(Control.PRESET_TOP_WIDE)
	clip.add_child(v)
	for bloc in [["Direction du projet", ["David-kini"]], ["Moteur", ["Godot Engine", "~Licence MIT"]],
			["Végétation, rochers, textures", ["Poly Haven", "~Rob Tuytel · Rico Cilliers · Jenelle van Heerden · James Ray Cock · Dario Barresi", "~CC0"]],
			["AK détaillé", ["Quantek Studio", "~CC BY 4.0"]], ["Modèles de personnages", ["Human ZBuilder (TurboSquid)"]],
			["Polices", ["Oswald · Barlow", "~SIL Open Font License"]], ["Musique et voix", ["~À venir"]],
			["Remerciements", ["Aux familles déplacées du Nord et du Sud-Kivu"]]]:
		var e: Label = T.texte(String(bloc[0]).to_upper(), 26, true, T.ACCENT2, 500)
		e.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		e.custom_minimum_size = Vector2(0, 70)
		e.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
		v.add_child(e)
		for ln in bloc[1]:
			var s: String = String(ln)
			var petit: bool = s.begins_with("~")
			var l: Label = T.texte(s.trim_prefix("~"), 22 if petit else 26, false, T.GRIS if petit else T.ENCRE)
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			v.add_child(l)
	# défilement continu
	await get_tree().process_frame
	if not is_instance_valid(v):
		return
	var h: float = clip.size.y
	var tw: Tween = v.create_tween().set_loops()
	v.position.y = h * 0.35
	tw.tween_property(v, "position:y", -v.size.y, 30.0).from(h)

## Titre du jeu en deux couleurs.
func _marque(taille: int) -> VBoxContainer:
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", int(taille * 0.3))
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	h.add_child(T.texte("L'EST", taille, true, T.ENCRE, 700))
	h.add_child(T.texte("N'OUBLIE PAS", taille, true, T.ACCENT, 700))
	v.add_child(h)
	return v
