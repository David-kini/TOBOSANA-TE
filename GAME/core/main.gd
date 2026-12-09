extends Node
## Point d'entrée. Applique le profil graphique puis charge la scène de test.

func _ready() -> void:
	QualityProfiles.apply_profile(Settings.get_profile())
	print("L'EST N'OUBLIE PAS - démarrage, profil: ", QualityProfiles.current_name())
	# « -- --campagne » : démarre la campagne (enchaînement des cartes) ; « --continuer » : reprend la sauvegarde
	if "--campagne" in OS.get_cmdline_user_args():
		Campaign.new_game()
	elif "--continuer" in OS.get_cmdline_user_args():
		Campaign.continue_game()
