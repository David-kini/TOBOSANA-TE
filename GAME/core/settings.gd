extends Node
## Paramètres généraux. Le choix manuel du profil est prioritaire sur la détection automatique.

const SAVE_PATH: String = "user://settings.cfg"

var manual_profile: String = ""

## Jeu exporté : les bâtiments sont dans un second paquet (MAKILA_batiments.pck, à côté de l'exe), pour que chaque
## fichier à télécharger reste sous 500 Mo. Chargé ici, dans le premier autoload, avant toute carte.
const PAQUET_BATIMENTS: String = "MAKILA_batiments.pck"
var paquet_batiments_ok: bool = true

func _init() -> void:
	if not OS.has_feature("template"):
		return
	var p: String = OS.get_executable_path().get_base_dir().path_join(PAQUET_BATIMENTS)
	if FileAccess.file_exists(p):
		paquet_batiments_ok = ProjectSettings.load_resource_pack(p, false)
	elif OS.has_feature("complet"):
		paquet_batiments_ok = false
		push_warning("Paquet des bâtiments introuvable : " + p)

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
