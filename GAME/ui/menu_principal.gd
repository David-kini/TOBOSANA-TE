extends MenuBase
## Menu principal : continuer, explorer une carte (choix de la carte et de la ville), charger, options, quitter.

func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_construire(Color(0.07, 0.09, 0.08))
	page(_accueil)

func _accueil() -> void:
	titre("L'EST N'OUBLIE PAS", 42)
	texte("Monde à explorer (version de travail, sans scénario)")
	boite.add_child(HSeparator.new())
	var der: String = Partie.plus_recente()
	if der != "":
		var d: Dictionary = Partie.lire(der)
		bouton("Continuer  (%s)" % String(d.get("nom", der)), _charger.bind(der))
	bouton("Explorer : choisir la carte et la ville", page.bind(page_cartes))
	bouton("Charger une partie", page.bind(page_sauvegardes.bind("", "Charger une partie")), der != "")
	bouton("Options", page.bind(_options))
	bouton("Quitter", get_tree().quit)
	texte("\nCarte graphique : %s" % RenderingServer.get_video_adapter_name())

func _options() -> void:
	titre("Options")
	texte("Qualité graphique")
	var prof: OptionButton = OptionButton.new()
	for i in Partie.PROFILS.size():
		prof.add_item(String(Partie.PROFILS[i][1]))
		if String(Partie.PROFILS[i][0]) == Partie.profil:
			prof.select(i)
	prof.item_selected.connect(func(i: int) -> void:
		Partie.profil = String(Partie.PROFILS[i][0])
		Partie.ecrire_options())
	boite.add_child(prof)
	texte("Heure d'arrivée sur une carte")
	var h: OptionButton = OptionButton.new()
	var heures: Array[float] = [7.0, 10.5, 14.0, 17.5, 19.0, 22.0]
	for i in heures.size():
		h.add_item("%d h %02d" % [int(heures[i]), int((heures[i] - floorf(heures[i])) * 60.0)])
		if absf(heures[i] - Partie.heure) < 0.1:
			h.select(i)
	h.item_selected.connect(func(i: int) -> void:
		Partie.heure = heures[i]
		Partie.ecrire_options())
	boite.add_child(h)
	texte("Nombre d'habitants autour du joueur")
	var n: HSlider = HSlider.new()
	n.min_value = 0
	n.max_value = 30
	n.step = 2
	n.value = Partie.nb_habitants
	var nl: Label = texte(str(Partie.nb_habitants))
	n.value_changed.connect(func(v: float) -> void:
		Partie.nb_habitants = int(v)
		nl.text = str(int(v))
		Partie.ecrire_options())
	boite.add_child(n)
	texte("Caméra (touche V en jeu)")
	var vu: OptionButton = OptionButton.new()
	vu.add_item("Première personne (genre Call of Duty)")
	vu.add_item("Troisième personne, derrière l'épaule (genre GTA)")
	vu.select(1 if Partie.vue == "tps" else 0)
	vu.item_selected.connect(func(i: int) -> void:
		Partie.vue = "tps" if i == 1 else "fps"
		Partie.ecrire_options())
	boite.add_child(vu)
	texte("Sensibilité de la souris")
	var s: HSlider = HSlider.new()
	s.min_value = 0.3
	s.max_value = 2.5
	s.step = 0.1
	s.value = Partie.sensibilite
	s.value_changed.connect(func(v: float) -> void:
		Partie.sensibilite = v
		Partie.ecrire_options())
	boite.add_child(s)
	bouton_retour()
