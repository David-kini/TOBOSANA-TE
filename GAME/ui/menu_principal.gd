extends MenuBase
## Menu principal (maquette Android du 15/12) : écran titre, puis Patrick en grand à droite et la navigation à gauche.
## Continuer, Campagne, Nouvelle partie, Missions et cartes, Charger / Sauvegarder, Personnages, Armurerie,
## Paramètres, Crédits, Quitter.

var _difficulte_choisie: String = ""
var _sur_titre: bool = false

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_construire()
	if Partie.titre_vu or OS.get_cmdline_user_args().has("--sans-titre"):
		page(_accueil)
	else:
		page(_titre)

func _unhandled_input(e: InputEvent) -> void:
	if _pages.is_empty():
		return
	if _sur_titre:
		if (e is InputEventKey and e.pressed) or (e is InputEventScreenTouch and e.pressed) or (e is InputEventMouseButton and e.pressed):
			_entrer()
			get_viewport().set_input_as_handled()
	elif e.is_action_pressed("ui_cancel"):
		retour()
		get_viewport().set_input_as_handled()

# ------------------------------------------------------------------ écran titre
func _titre() -> void:
	_sur_titre = true
	fond_page(T.image("nuit.jpg"), "plein", 0.5, 1.0, false)
	var v: VBoxContainer = VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.offset_bottom = -120
	ecran.add_child(v)
	var logo: VBoxContainer = VBoxContainer.new()   # les deux lignes serrées, comme la maquette
	logo.add_theme_constant_override("separation", -40)
	logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(logo)
	for ln in [["L'EST", T.ENCRE], ["N'OUBLIE PAS", T.ACCENT]]:
		var l: Label = T.texte(String(ln[0]), 108, true, ln[1] as Color, 700)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		logo.add_child(l)
	var s: Label = T.texte(("V E R S I O N   N A V I G A T E U R" if OS.has_feature("web") else "D É M O   ·   P R E M I È R E   M I S S I O N" if Partie.demo() else "K I V U   ·   2 0 1 2  –  2 0 2 6"), 24, false, T.ACCENT2 if Partie.demo() else T.GRIS, 600)
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(s)
	var tactile: bool = Partie.tactile_actif()
	var go: Button = Button.new()
	go.flat = true
	go.text = ("TOUCHEZ L'ÉCRAN POUR COMMENCER" if tactile else "APPUYEZ SUR UNE TOUCHE POUR COMMENCER")
	go.add_theme_font_override("font", T.police(true, 500))
	go.add_theme_font_size_override("font_size", 30)
	for st in ["normal", "hover", "pressed", "focus"]:
		go.add_theme_stylebox_override(st, StyleBoxEmpty.new())
	go.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	go.vertical_icon_alignment = VERTICAL_ALIGNMENT_BOTTOM
	go.alignment = HORIZONTAL_ALIGNMENT_CENTER
	go.offset_top = 470
	go.offset_bottom = -110
	go.pressed.connect(_entrer)
	ecran.add_child(go)
	var tw: Tween = go.create_tween().set_loops()
	tw.tween_property(go, "modulate:a", 0.35, 0.8)
	tw.tween_property(go, "modulate:a", 1.0, 0.8)
	var bas: HBoxContainer = HBoxContainer.new()
	bas.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bas.offset_left = T.MARGE
	bas.offset_right = -T.MARGE
	bas.offset_top = -52
	bas.offset_bottom = -20
	bas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ecran.add_child(bas)
	var g: Label = T.texte("%s · %s" % ["Démo" if Partie.demo() else "Version de travail", "Navigateur" if OS.has_feature("web") else ("Android" if OS.has_feature("android") else "PC")], 21, false, T.GRIS)
	g.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bas.add_child(g)
	bas.add_child(T.texte("Les lieux sont réels, les personnages sont fictifs.", 21, false, T.GRIS))

func _entrer() -> void:
	_sur_titre = false
	Partie.titre_vu = true
	_pages.clear()
	page(_accueil)

# ------------------------------------------------------------------ accueil
func _accueil() -> void:
	fond_page(T.image("menu_fond.jpg"), "gauche", 0.0, 0.7)
	# Patrick en grand, à droite
	var heros: TextureRect = TextureRect.new()
	heros.texture = T.image("patrick.png")
	heros.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	heros.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
	heros.mouse_filter = Control.MOUSE_FILTER_IGNORE
	heros.anchor_left = 0.76
	heros.anchor_right = 0.76
	heros.offset_left = -494
	heros.offset_right = 0
	heros.offset_top = 12
	heros.offset_bottom = 12 + 1200
	ecran.add_child(heros)
	var bas: TextureRect = T.degrade(PackedColorArray([Color(0.031, 0.039, 0.035, 0.95), Color(0.031, 0.039, 0.035, 0.0)]), PackedFloat32Array([0.0, 1.0]), true)
	bas.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bas.offset_top = -220
	bas.offset_bottom = 0
	ecran.add_child(bas)
	# titre du jeu
	var marque: VBoxContainer = _marque(52)
	marque.position = Vector2(T.MARGE, 34)
	ecran.add_child(marque)
	marque.add_child(T.texte("K I V U  ·  2 0 1 2 – 2 0 2 6", 19, false, T.GRIS, 600))
	# navigation
	boite = VBoxContainer.new()
	boite.add_theme_constant_override("separation", 0)
	boite.position = Vector2(T.MARGE, 164)
	boite.custom_minimum_size = Vector2(500, 0)
	ecran.add_child(boite)
	var der: String = Partie.plus_recente()
	var dd: Dictionary = Partie.lire(der) if der != "" else {}
	var cont: Button = T.bouton_nav("Continuer")
	cont.pressed.connect(_continuer)
	boite.add_child(cont)
	if not dd.is_empty():   # rappel discret de l'endroit où l'on reprend, à droite du mot
		var ou: Label = T.texte(_ou_reprendre(dd), 21, false, Color("d5cec2"))
		ou.position = Vector2(28 + T.police(true, 500).get_string_size("CONTINUER", HORIZONTAL_ALIGNMENT_LEFT, -1, 31).x + 18, 15)
		ou.mouse_filter = Control.MOUSE_FILTER_IGNORE
		cont.add_child(ou)
	_nav("Campagne", page.bind(_campagne))
	_nav("Nouvelle partie", _nouvelle_partie)
	_nav("Missions et cartes", page.bind(page_cartes))
	_nav("Charger / Sauvegarder", page.bind(page_sauvegardes.bind("", "")))
	var sep: ColorRect = ColorRect.new()
	sep.color = T.LIGNE
	sep.custom_minimum_size = Vector2(320, 2)
	sep.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	var marge: MarginContainer = MarginContainer.new()
	marge.add_theme_constant_override("margin_left", 24)
	marge.add_theme_constant_override("margin_top", 9)
	marge.add_theme_constant_override("margin_bottom", 9)
	marge.add_child(sep)
	boite.add_child(marge)
	_nav("Personnages", page.bind(page_personnages))
	_nav("Armurerie", page.bind(page_armurerie))
	_nav("Paramètres", page.bind(page_parametres))
	_nav("Crédits", page.bind(page_credits))
	_nav("Quitter", _quitter)
	# carte « Reprendre »
	var p: PanelContainer = T.panneau(22, 16)
	p.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	p.offset_left = -420
	p.offset_right = -48
	p.offset_top = 236
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	ecran.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	p.add_child(v)
	v.add_child(T.etiquette("Reprendre"))
	var st: Dictionary = Campaign.current() if Campaign.index >= 0 else _etape_sauvee()
	var titre_r: String = String(st.get("chapitre", "Prologue"))
	var sous: String = "Nouvelle partie : le village de Kivunda"
	if not dd.is_empty():
		var chap_s: String = String(dd.get("chapitre", ""))
		var carte_s: String = String(dd.get("carte", ""))
		titre_r = chap_s if chap_s != "" else "%s · %s" % (MenuBase.INFOS_CARTES.get(carte_s, ["", Partie.nom_court(carte_s)]) as Array).slice(0, 2)
		var point: String = String(dd.get("nom", "")).get_slice(" — ", 0).trim_prefix("Arrivée : ")
		sous = "%s · %s · point de sauvegarde « %s »" % [String(dd.get("lieu", Partie.nom_court(carte_s))).get_slice(" (", 0), _date(String(dd.get("date_texte", ""))), point]
	var lt: Label = T.texte(titre_r, 30, true, T.ENCRE, 500)
	lt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(lt)
	var ls: Label = T.texte(sous, 21, false, T.GRIS)
	ls.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(ls)
	var b: ProgressBar = T.barre(_progression(), 8)
	v.add_child(b)
	# nom du héros
	var idt: VBoxContainer = VBoxContainer.new()
	idt.add_theme_constant_override("separation", 0)
	idt.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	idt.offset_left = -500
	idt.offset_right = -48
	idt.offset_top = -96
	idt.offset_bottom = -24
	idt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ecran.add_child(idt)
	var n1: Label = T.texte("PATRICK MBUYI", 40, true)
	n1.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	idt.add_child(n1)
	var n2: Label = T.texte("Civil de Kivunda, né en 1992", 22, false, T.GRIS)
	n2.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	idt.add_child(n2)

## « ch. 1 · Rutshuru » ou « Rutshuru » : où reprend la dernière sauvegarde.
func _ou_reprendre(dd: Dictionary) -> String:
	var c: String = String(dd.get("chapitre", ""))
	var lieu: String = Partie.nom_court(String(dd.get("carte", ""))).get_slice(" (", 0)
	if c.begins_with("Prologue"):
		return "prologue · " + lieu
	if c != "" and c.get_slice(".", 0).is_valid_int():
		return "ch. %s · %s" % [c.get_slice(".", 0), lieu]
	return lieu

func _nav(t: String, action: Callable) -> Button:
	var b: Button = T.bouton_nav(t)
	b.pressed.connect(action)
	boite.add_child(b)
	return b

func _continuer() -> void:
	var der: String = Partie.plus_recente()
	if der != "":
		Partie.charger(der)
	else:
		_nouvelle_partie()

func _quitter() -> void:
	var v: VBoxContainer = fenetre("Quitter le jeu ?", 760)
	var der: String = Partie.plus_recente()
	var l: Label = T.texte("Votre progression est enregistrée dans vos sauvegardes." if der != "" else "Vous n'avez pas encore de sauvegarde.", 24, false, Color("d5cec2"))
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(l)
	var non: Button = T.bouton("Annuler")
	non.pressed.connect(fermer_fenetre)
	var oui: Button = T.bouton("Quitter", true)
	oui.pressed.connect(get_tree().quit)
	actions_fenetre(v, [non, oui])

# ------------------------------------------------------------------ campagne
func _etape_sauvee() -> Dictionary:
	if FileAccess.file_exists(Campaign.SAVE):
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(Campaign.SAVE))
		if d is Dictionary:
			var i: int = clampi(int((d as Dictionary).get("etape", 0)), 0, Campaign.steps.size() - 1)
			return Campaign.steps[i]
	return {} if Campaign.steps.is_empty() else Campaign.steps[0]

func _index_sauve() -> int:
	var st: Dictionary = _etape_sauvee()
	return maxi(0, Campaign.steps.find(st))

func _progression() -> float:
	return float(_index_sauve() + 1) / float(maxi(1, Campaign.steps.size()))

## Chapitres dans l'ordre de campagne.json : [{nom, etapes: [...]}].
func _chapitres() -> Array:
	var out: Array = []
	for st in Campaign.steps:
		var c: String = String(st["chapitre"])
		if out.is_empty() or String(out[-1]["nom"]) != c:
			out.append({"nom": c, "etapes": []})
		(out[-1]["etapes"] as Array).append(st)
	return out

const LIEUX_CHAPITRES: Dictionary = {"Prologue": "Kivunda · 2012", "1. La terre oubliée": "Rutshuru", "2. Le dernier départ": "Camps à l'ouest de Goma",
	"3. Les voix du silence": "Walikale · Buleusa", "4. La ville sous tension": "Goma", "5. Les témoins": "Minova · Sud-Kivu", "6. L'espoir": "Hauteurs de Pinga"}

func _campagne() -> void:
	var zone: Control = cadre("Campagne", T.image("rutshuru.jpg"), 0.72)
	pastille("Progression %d %%" % int(round(_progression() * 100.0)))
	var np: Button = T.bouton("Nouvelle partie", false, 26)
	np.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	np.custom_minimum_size = Vector2(0, 64)
	np.pressed.connect(_nouvelle_partie)
	barre.add_child(np)
	var co: Button = T.bouton("Continuer", true, 26)
	co.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	co.custom_minimum_size = Vector2(0, 64)
	co.pressed.connect(_continuer)
	barre.add_child(co)
	var actuel: String = String(_etape_sauvee().get("chapitre", ""))
	var chap: Array = _chapitres()
	var i_actuel: int = 0
	for i in chap.size():
		if String(chap[i]["nom"]) == actuel:
			i_actuel = i
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", 14)
	h.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	zone.add_child(h)
	for i in chap.size():
		var c: Dictionary = chap[i]
		var nom: String = String(c["nom"])
		var num: String = "Prologue" if nom == "Prologue" else "Chapitre " + nom.get_slice(".", 0)
		var titre_c: String = "Kivunda brûle" if nom == "Prologue" else nom.get_slice(". ", 1)
		var etapes: Array = c["etapes"]
		var carte_c: String = Partie.carte_monde(String((etapes[0] as Dictionary)["carte"]))
		var img: Texture2D = T.image("nuit.jpg") if nom == "Prologue" else T.image_carte(carte_c)
		var verrou: bool = i > i_actuel or (Partie.demo() and i > 0)
		var sous: String = String(LIEUX_CHAPITRES.get(nom, ""))
		var b: Button = T.carte(img, num, titre_c, sous, i == i_actuel, verrou, 30)
		if i < i_actuel:
			b.add_child(T.termine())
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.pressed.connect(_ouvrir_chapitre.bind(c, verrou))
		h.add_child(b)
	astuce("Touchez un chapitre pour voir ses missions. Les chapitres se débloquent en avançant dans l'histoire.")

func _ouvrir_chapitre(c: Dictionary, verrou: bool) -> void:
	var v: VBoxContainer = fenetre(String(c["nom"]), 1000)
	if verrou:
		v.add_child(T.texte("Ce chapitre se débloque en terminant le précédent.", 24, false, Color("d5cec2")))
	for st in c["etapes"]:
		var d: Dictionary = st
		var h: HBoxContainer = HBoxContainer.new()
		h.add_theme_constant_override("separation", 16)
		var tv: VBoxContainer = VBoxContainer.new()
		tv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		tv.add_theme_constant_override("separation", 0)
		tv.add_child(T.texte(String(d["titre"]), 28, true, T.ENCRE, 500))
		tv.add_child(T.texte("%s · %s" % [String(d.get("lieu", "")), String(d.get("date", ""))], 20, false, T.GRIS))
		h.add_child(tv)
		var j: Button = T.bouton("Jouer", false, 24)
		j.custom_minimum_size = Vector2(140, 60)
		var premiere: bool = String(d.get("id", "")) == String((Campaign.steps[0] as Dictionary).get("id", "")) if not Campaign.steps.is_empty() else true
		j.disabled = verrou or (Partie.demo() and not premiere)
		if Partie.demo() and not premiere:
			j.text = "VERSION COMPLÈTE"
		j.pressed.connect(func() -> void: Partie.aller(Partie.carte_monde(String(d["carte"])), "", String(d["titre"]), String(d["chapitre"])))
		h.add_child(j)
		v.add_child(h)
	var f: Button = T.bouton("Fermer")
	f.pressed.connect(fermer_fenetre)
	actions_fenetre(v, [f])

func _nouvelle_partie() -> void:
	if _difficulte_choisie == "":
		_difficulte_choisie = Partie.difficulte
	var v: VBoxContainer = fenetre("Nouvelle partie", 960)
	v.add_child(T.etiquette("Difficulté"))
	var g: HBoxContainer = HBoxContainer.new()
	g.add_theme_constant_override("separation", 14)
	v.add_child(g)
	for d in [["civil", "Civil", "Ennemis moins précis, santé qui revient vite. Pour découvrir l'histoire."],
			["soldat", "Soldat", "L'expérience prévue. Conseillé pour une première partie."],
			["veteran", "Vétéran", "Peu de munitions, ennemis qui contournent. Pour les habitués."]]:
		var id: String = String(d[0])
		var b: Button = Button.new()
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size = Vector2(0, 150)
		var choisi: bool = id == _difficulte_choisie
		b.add_theme_stylebox_override("normal", T.boite(Color(T.ACCENT, 0.12) if choisi else Color(0, 0, 0, 0.2), T.ACCENT if choisi else T.LIGNE, 8, 2, 16, 12))
		var bv: VBoxContainer = VBoxContainer.new()
		bv.mouse_filter = Control.MOUSE_FILTER_IGNORE
		bv.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		bv.offset_left = 16
		bv.offset_top = 12
		bv.offset_right = -14
		bv.add_child(T.texte(String(d[1]).to_upper(), 30, true))
		var l: Label = T.texte(String(d[2]), 20, false, T.GRIS)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		bv.add_child(l)
		b.add_child(bv)
		b.pressed.connect(func() -> void:
			_difficulte_choisie = id
			_nouvelle_partie())
		g.add_child(b)
	v.add_child(ligne("Retour en arrière", "12 sauvegardes automatiques pour revenir avant une erreur", T.interrupteur(Partie.retour_arriere, func(on: bool) -> void: Partie.retour_arriere = on)))
	v.add_child(ligne("Sous-titres", "Dialogues en lingala et swahili sous-titrés en français", T.interrupteur(Partie.sous_titres, func(on: bool) -> void: Partie.sous_titres = on)))
	var non: Button = T.bouton("Annuler")
	non.pressed.connect(fermer_fenetre)
	var oui: Button = T.bouton("Commencer le prologue", true)
	oui.pressed.connect(func() -> void:
		Partie.difficulte = _difficulte_choisie
		Partie.ecrire_options()
		if not Campaign.steps.is_empty():
			Campaign.index = 0
			Campaign._save()
			var st: Dictionary = Campaign.steps[0]
			Partie.aller(Partie.carte_monde(String(st["carte"])), "", String(st["titre"]), String(st["chapitre"]))
		else:
			Partie.aller("kivunda"))
	actions_fenetre(v, [non, oui])
