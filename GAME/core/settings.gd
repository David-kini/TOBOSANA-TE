extends Node
## Paramètres généraux. Le choix manuel du profil est prioritaire sur la détection automatique.

const SAVE_PATH: String = "user://settings.cfg"

var manual_profile: String = ""

func _ready() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) == OK:
		manual_profile = str(cfg.get_value("graphics", "profile", ""))

func get_profile() -> String:
	if manual_profile != "":
		return manual_profile
	return QualityProfiles.detect_auto()

func set_manual_profile(profile_name: String) -> void:
	manual_profile = profile_name
	var cfg := ConfigFile.new()
	cfg.set_value("graphics", "profile", profile_name)
	cfg.save(SAVE_PATH)
