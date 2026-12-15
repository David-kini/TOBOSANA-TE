class_name MenuPause
extends MenuBase
## Menu pause (maquette Android du 15/12) : le jeu figé et assombri derrière, navigation à gauche
## (reprendre, dernier point, revenir en arrière, sauvegarder, charger, paramètres, aller ailleurs, menu principal),
## mission et bilan à droite. Sert aussi d'écran « Patrick est tombé ».

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_WHEN_PAUSED
	en_jeu = true
	_construire(Color(0, 0, 0, 0))
	visible = false

func ouvrir() -> void:
	visible = true
	_mode_sauvegarde = "charger"
	_pages.clear()
	page(_accueil)

func ouvrir_mort() -> void:
	visible = true
	_pages.clear()
	page(_mort)

func fermer() -> void:
	fermer_fenetre()
	visible = false

func _unhandled_input(e: InputEvent) -> void:
	if not visible:
		return
	if e is InputEventKey and e.pressed and not e.echo and (e as InputEventKey).physical_keycode == KEY_ESCAPE:
		if _pages.size() <= 1 and _fenetre == null and monde != null and not bool((monde.get("joueur") as Node).get("est_mort")):
			monde.call("reprendre")
		else:
			retour()
		get_viewport().set_input_as_handled()

## Image du jeu au moment de la pause.
func _fond_jeu() -> void:
	var img: Image = monde.get("_image_pause") if monde != null else null
	var tex: Texture2D = ImageTexture.create_from_image(img) if img != null and not img.is_empty() else T.image("pause_fond.jpg")
	# jeu figé, flouté et assombri derrière le menu (maquette : blur 3 px, luminosité 55 %)
	fond_page(T.flou(tex, 200), "gauche", 0.0, 0.55)

func _haut(titre_p: String) -> void:
	barre = HBoxContainer.new()
	barre.set_anchors_preset(Control.PRESET_TOP_WIDE)
	barre.offset_left = T.MARGE
	barre.offset_right = -T.MARGE
	barre.offset_top = 26
	barre.offset_bottom = 94
	ecran.add_child(barre)
	var l: Label = T.texte(titre_p.to_upper(), 48, true)
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	barre.add_child(l)
	if monde != null:
		var t: int = int(float(monde.get("temps_jeu")) / 60.0)
		pastille("%s · %d min" % [Partie.nom_court(String(monde.get("carte_id"))), t])

func _nav_pause(entrees: Array) -> void:
	boite = VBoxContainer.new()
	boite.add_theme_constant_override("separation", 4)
	boite.position = Vector2(T.MARGE, 140)
	boite.custom_minimum_size = Vector2(500, 0)
	ecran.add_child(boite)
	for e in entrees:
		var b: Button = T.bouton_nav(String(e[0]), 32)
		b.custom_minimum_size = Vector2(0, 60)
		b.disabled = not (e[1] as Callable).is_valid()
		if (e[1] as Callable).is_valid():
			b.pressed.connect(e[1] as Callable)
		boite.add_child(b)

func _accueil() -> void:
	_fond_jeu()
	_haut("Pause")
	var dernier: Array[Dictionary] = Partie.liste("auto_")
	_nav_pause([
		["Reprendre", Callable(monde, "reprendre")],
		["Reprendre au dernier point", _charger.bind(String(dernier[0]["emplacement"])) if not dernier.is_empty() else Callable()],
		["Revenir en arrière", page.bind(page_sauvegardes.bind("auto_", ""))],
		["Sauvegarder", func() -> void:
			_mode_sauvegarde = "sauver"
			page(page_sauvegardes.bind("", ""))],
		["Paramètres", page.bind(page_parametres)],
		["Aller ailleurs", page.bind(page_cartes_libre)],
		["Menu principal", Partie.menu_principal],
		["Quitter le jeu", get_tree().quit],
	])
	_panneaux_droite()

func _panneaux_droite() -> void:
	var col: VBoxContainer = VBoxContainer.new()
	col.add_theme_constant_override("separation", 16)
	col.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	col.offset_left = -620
	col.offset_right = -T.MARGE
	col.offset_top = 140
	col.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	ecran.add_child(col)
	var p: PanelContainer = T.panneau(24, 18)
	col.add_child(p)
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	p.add_child(v)
	if Partie.mission != "":
		v.add_child(T.etiquette(Partie.chapitre if Partie.chapitre != "" else "Mission"))
		var lt: Label = T.texte(Partie.mission.to_upper(), 32, true)
		lt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(lt)
		var l: Label = T.texte("Scénario de la mission à venir : la carte se joue pour l'instant en exploration libre.", 22, false, Color("d5cec2"))
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(l)
	else:
		v.add_child(T.etiquette("Exploration libre"))
		var lt2: Label = T.texte(String(MenuBase.INFOS_CARTES.get(String(monde.get("carte_id")) if monde != null else Partie.carte, ["", Partie.nom_court(Partie.carte)])[1]).to_upper(), 30, true)
		lt2.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(lt2)
	if monde != null:
		var h: float = float(monde.get("heure"))
		v.add_child(T.texte("%s · %02d h %02d" % [String(monde.get("lieu_courant")), int(h), int((h - floorf(h)) * 60.0)], 22, false, T.GRIS))
	# bilan
	var p2: PanelContainer = T.panneau(24, 14)
	col.add_child(p2)
	var g: HBoxContainer = HBoxContainer.new()
	g.add_theme_constant_override("separation", 40)
	p2.add_child(g)
	var morts: int = 0
	var blesses: int = 0
	if monde != null:
		var pop: Node = monde.get("population")
		if pop != null and pop.get("morts") != null:
			morts = (pop.get("morts") as Variant).size()
		blesses = int(monde.get("_civils_blesses"))
	for st in [["M23 neutralisés", str(morts)], ["Civils blessés", str(blesses)], ["Difficulté", Partie.difficulte.capitalize()]]:
		var sv: VBoxContainer = VBoxContainer.new()
		sv.add_theme_constant_override("separation", 0)
		sv.add_child(T.etiquette(String(st[0])))
		sv.add_child(T.texte(String(st[1]), 40, true))
		g.add_child(sv)

func _mort() -> void:
	_fond_jeu()
	_haut("Patrick est tombé")
	var der: Array[Dictionary] = Partie.liste("auto_")
	_nav_pause([
		["Reprendre au dernier point", _charger.bind(String(der[0]["emplacement"])) if not der.is_empty() else Callable()],
		["Revenir plus en arrière", page.bind(page_sauvegardes.bind("auto_", ""))],
		["Recommencer la carte", Callable(monde, "recommencer_carte")],
		["Menu principal", Partie.menu_principal],
	])
	_panneaux_droite()
