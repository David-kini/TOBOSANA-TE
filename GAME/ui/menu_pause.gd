class_name MenuPause
extends MenuBase
## Menu pause (Échap) : reprendre, sauvegarder (3 emplacements), charger, revenir en arrière (historique des points
## de sauvegarde), aller ailleurs (carte / ville), menu principal. Sert aussi d'écran « Patrick est tombé ».

var monde: Node   ## la scène Monde

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_WHEN_PAUSED
	_construire(Color(0.0, 0.0, 0.0, 0.65))
	visible = false

func ouvrir() -> void:
	visible = true
	_pages.clear()
	page(_accueil)

func ouvrir_mort() -> void:
	visible = true
	_pages.clear()
	page(_mort)

func fermer() -> void:
	visible = false

func _accueil() -> void:
	titre("Pause")
	bouton("Reprendre", monde.reprendre)
	bouton("Sauvegarder", page.bind(_sauver))
	bouton("Charger une partie", page.bind(page_sauvegardes.bind("", "Charger une partie")))
	bouton("Revenir en arrière (points de sauvegarde)", page.bind(page_sauvegardes.bind("auto_", "Revenir en arrière")))
	bouton("Aller ailleurs : autre carte ou autre ville", page.bind(page_cartes))
	bouton("Menu principal", Partie.menu_principal)
	bouton("Quitter le jeu", get_tree().quit)

func _mort() -> void:
	titre("Patrick est tombé", 36)
	var der: Array[Dictionary] = Partie.liste("auto_")
	if not der.is_empty():
		bouton("Reprendre au dernier point de sauvegarde", _charger.bind(String(der[0]["emplacement"])))
	bouton("Revenir plus en arrière", page.bind(page_sauvegardes.bind("auto_", "Revenir en arrière")))
	bouton("Charger une partie", page.bind(page_sauvegardes.bind("", "Charger une partie")))
	bouton("Recommencer au début de la carte", monde.recommencer_carte)
	bouton("Menu principal", Partie.menu_principal)

func _sauver() -> void:
	titre("Sauvegarder")
	for i in range(1, 4):
		var emp: String = "manuel_%d" % i
		var d: Dictionary = Partie.lire(emp)
		var t: String = "Emplacement %d : vide" % i if d.is_empty() else "Emplacement %d : %s (%s) — remplacer" % [i, String(d.get("nom", "")), _date(String(d.get("date_texte", "")))]
		bouton(t, _sauver_dans.bind(emp))
	bouton_retour()

func _sauver_dans(emp: String) -> void:
	monde.sauvegarder(emp, "Sauvegarde manuelle")
	retour()
