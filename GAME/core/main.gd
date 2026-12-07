extends Node
## Point d'entrée. Applique le profil graphique puis charge la scène de test.

func _ready() -> void:
	QualityProfiles.apply_profile(Settings.get_profile())
	print("L'EST N'OUBLIE PAS - démarrage, profil: ", QualityProfiles.current_name())
