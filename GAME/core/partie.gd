extends Node
## Autoload « Partie » : état de la partie en cours (carte, lieu, réglages) et SAUVEGARDES.
##
## Emplacements (dossier user://sauvegardes/) :
##   - manuel_1.json … manuel_3.json : sauvegardes choisies par le joueur (menu pause) ;
##   - rapide.json : F5 (F8 recharge) ;
##   - auto_<n>.json : points de sauvegarde automatiques (drapeaux sur la carte, changement de lieu, toutes les 3 min).
##     On garde les AUTO_MAX derniers : c'est l'historique « Revenir en arrière ».
## Chaque fichier a une vignette .png à côté (capture de l'écran au moment de la sauvegarde).

const DOSSIER: String = "user://sauvegardes/"
const AUTO_MAX: int = 12
const VERSION: int = 1

## Cartes jouables : id -> [nom affiché, classe de zone]
const CARTES: Array[Array] = [
	["kivunda", "Territoire de Rutshuru : Kivunda et la cité de Rutshuru (zone 1)"],
	["mabila", "Forêts de Walikale / Buleusa (zone 2)"],
	["camps", "Camps de déplacés à l'ouest de Goma (zone 3)"],
	["goma", "Goma (zone 4)"],
	["pinga", "Hauteurs de Pinga (zone 5)"],
	["sud_kivu", "Rive du lac Kivu : Minova (zone 6)"],
]
const PROFILS: Array[Array] = [
	["PC_MODESTE", "PC modeste (Intel HD 4600, petits PC)"],
	["PC_FORET_LEGERE", "PC léger"],
	["PC_FORET_MOYENNE", "PC moyen (vrais arbres allégés)"],
	["PC_LIGHT", "PC complet (carte graphique dédiée conseillée)"],
	["PC_ULTRA", "PC ultra (carte graphique puissante)"],
	["ANDROID_ULTRA_LIGHT_FORET_LEGERE", "Le plus léger possible (test)"],
	["ANDROID_FORET_LEGERE", "Android (forêt allégée)"],
]
## Les 4 versions du jeu (menu Paramètres) : [nom affiché, détail, profil graphique].
const VERSIONS: Array[Array] = [
	["PC normal", "Vrais arbres allégés", "PC_FORET_MOYENNE"],
	["PC léger", "Petite carte graphique", "PC_FORET_LEGERE"],
	["PC modeste", "Intel HD, petits PC", "PC_MODESTE"],
	["Android", "Téléphones récents", "ANDROID_FORET_LEGERE"],
	["Android léger", "Petits téléphones", "ANDROID_ULTRA_LIGHT_FORET_LEGERE"],
]

var carte: String = "kivunda"
var lieu: String = ""            ## nom du lieu de départ choisi (vide = départ de la carte)
var profil: String = "PC_FORET_LEGERE"
var _options_lues: Dictionary = {}
var _profil_auto_fait: bool = false
var heure: float = 7.25   ## 07 h 15 : soleil bas, ombres longues, lumière chaude (rendu plus « cinéma » que 10 h 30)
var sensibilite: float = 1.0
var nb_habitants: int = 14       ## habitants autour du joueur (PC modeste : 10-14)
## Caméra : "fps" = première personne (genre Call of Duty), "tps" = troisième personne derrière l'épaule (genre GTA). Touche V.
var vue: String = "fps"
## Réglages ajoutés avec les menus de la maquette Android (15/12). Enregistrés dans options.json.
var difficulte: String = "soldat"      ## civil | soldat | veteran (pas encore branché sur l'IA ennemie)
var retour_arriere: bool = true        ## points de sauvegarde automatiques (historique « Revenir en arrière »)
var tactile: String = "auto"           ## auto | oui | non : commandes tactiles à l'écran
var joystick: String = "flottant"      ## flottant | fixe
var sens_tactile: float = 1.0          ## sensibilité du regard au doigt
var aide_visee: bool = true            ## (réglage enregistré, effet à venir)
var vibrations: bool = true
var afficher_fps: bool = true        ## version de test : compteur d'images par seconde affiché par défaut
var sous_titres: bool = true
var taille_sous_titres: int = 1        ## 0 petite, 1 normale, 2 grande
var indicateur_tirs: bool = true       ## (réglage enregistré, effet à venir)
var vol_general: float = 80.0
var vol_musique: float = 60.0
var vol_effets: float = 85.0
var vol_voix: float = 100.0
var langue: String = "fr"
var arme_depart: String = "ak"        ## arme en main à l'arrivée sur une carte (Armurerie)
var mission: String = ""              ## titre de la mission en cours (vide = exploration libre)
var chapitre: String = ""
var titre_vu: bool = false            ## l'écran titre ne s'affiche qu'au lancement
## Démo PC : seulement la première mission (prologue « La vie au village ») et la carte de Rutshuru / Kivunda.
## Activée par l'étiquette d'export « demo » (préréglage « Windows démo ») ou, pour les tests, l'argument -- --demo.
const CARTE_DEMO: String = "kivunda"
## Version navigateur (export Web) : comme la démo, seule la carte de Rutshuru / Kivunda est dans le téléchargement.
static func demo() -> bool:
	return OS.has_feature("demo") or OS.has_feature("web") or OS.get_cmdline_user_args().has("--demo")

## Touches PC, modifiables dans Paramètres > Touches (PC). Code : « k:<touche physique> » ou « m:<bouton souris> ».
## Touches physiques : la place sur le clavier compte, donc ZQSD en AZERTY = WASD en QWERTY.
const TOUCHES: Array[Array] = [
	["avancer", "Avancer", "k:%d" % KEY_W], ["reculer", "Reculer", "k:%d" % KEY_S],
	["gauche", "Aller à gauche", "k:%d" % KEY_A], ["droite", "Aller à droite", "k:%d" % KEY_D],
	["courir", "Courir", "k:%d" % KEY_SHIFT], ["sauter", "Sauter (frein en voiture)", "k:%d" % KEY_SPACE],
	["accroupir", "S'accroupir / se relever", "k:%d" % KEY_C],
	["tirer", "Tirer / frapper", "m:%d" % MOUSE_BUTTON_LEFT], ["viser", "Viser", "m:%d" % MOUSE_BUTTON_RIGHT],
	["recharger", "Recharger", "k:%d" % KEY_R],
	["arme_ak", "Prendre l'AK", "k:%d" % KEY_1], ["arme_machette", "Prendre la machette", "k:%d" % KEY_2],
	["agir", "Agir (parler, monter, descendre)", "k:%d" % KEY_E],
	["camera", "Caméra 1re / 3e personne", "k:%d" % KEY_V],
	["sauver", "Sauvegarde rapide", "k:%d" % KEY_F5], ["charger", "Charger la sauvegarde rapide", "k:%d" % KEY_F9],
	["fps", "Afficher / cacher les FPS", "k:%d" % KEY_F2],
	["pause", "Pause (Échap marche toujours)", "k:%d" % KEY_P],
]
var touches: Dictionary = {}   ## id -> code ; seules les touches changées sont différentes des valeurs par défaut

static func touche_defaut(id: String) -> String:
	for t in TOUCHES:
		if String(t[0]) == id:
			return String(t[2])
	return ""

func touche(id: String) -> String:
	return String(touches.get(id, touche_defaut(id)))

static func evenement(code: String) -> InputEvent:
	if code.begins_with("m:"):
		var m: InputEventMouseButton = InputEventMouseButton.new()
		m.button_index = int(code.substr(2)) as MouseButton
		return m
	var k: InputEventKey = InputEventKey.new()
	k.physical_keycode = int(code.substr(2)) as Key
	return k

## Nom lisible d'une touche, avec la lettre du clavier du joueur (Z sur un AZERTY pour la touche « W »).
static func nom_touche(code: String) -> String:
	if code.begins_with("m:"):
		match int(code.substr(2)):
			MOUSE_BUTTON_LEFT: return "Clic gauche"
			MOUSE_BUTTON_RIGHT: return "Clic droit"
			MOUSE_BUTTON_MIDDLE: return "Clic molette"
			MOUSE_BUTTON_XBUTTON1: return "Souris 4"
			MOUSE_BUTTON_XBUTTON2: return "Souris 5"
		return "Souris %s" % code.substr(2)
	var phys: Key = int(code.substr(2)) as Key
	if OS.has_feature("web"):
		# le navigateur ne dit pas à Godot la disposition du clavier : on montre la lettre QWERTY et la lettre AZERTY
		match phys:
			KEY_W: return "Z/W"
			KEY_A: return "Q/A"
			KEY_Q: return "A/Q"
			KEY_Z: return "W/Z"
	var k: Key = DisplayServer.keyboard_get_keycode_from_physical(phys) if DisplayServer.get_name() != "headless" and not OS.has_feature("web") else phys
	var n: String = OS.get_keycode_string(k if k != KEY_NONE else phys)
	match n:
		"Shift": return "Maj"
		"Space": return "Espace"
		"Escape": return "Échap"
		"Ctrl": return "Ctrl"
		"Tab": return "Tab"
		"Enter": return "Entrée"
	return n

## Remplit l'InputMap de Godot avec les touches actuelles (au lancement et après chaque changement).
func appliquer_touches() -> void:
	for t in TOUCHES:
		var id: String = String(t[0])
		if not InputMap.has_action(id):
			InputMap.add_action(id)
		InputMap.action_erase_events(id)
		InputMap.action_add_event(id, evenement(touche(id)))

## Change une touche. Si elle servait déjà à une autre action, les deux actions échangent leurs touches.
func changer_touche(id: String, code: String) -> void:
	var ancien: String = touche(id)
	for t in TOUCHES:
		var autre: String = String(t[0])
		if autre != id and touche(autre) == code:
			touches[autre] = ancien
	touches[id] = code
	appliquer_touches()
	ecrire_options()

func touches_par_defaut() -> void:
	touches.clear()
	appliquer_touches()
	ecrire_options()

## Données d'une sauvegarde à appliquer quand la carte est prête (vide = nouvelle arrivée sur la carte).
var a_charger: Dictionary = {}

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(DOSSIER)
	_lire_options()
	_profil_auto()
	appliquer_touches()
	# lancement direct d'une carte (tests, raccourcis) : -- --carte=goma --lieu="Marché central" --profil=PC_LIGHT --heure=22
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--carte="): carte = a.substr(8)
		elif a.begins_with("--lieu="): lieu = a.substr(7)
		elif a.begins_with("--profil="): profil = a.substr(9)
		elif a.begins_with("--heure="): heure = float(a.substr(8))
		elif a.begins_with("--vue="): vue = "tps" if a.substr(6) == "tps" else "fps"
		elif a.begins_with("--tactile="): tactile = a.substr(10)
	_appliquer_volume()

## Carte graphique intégrée Intel (HD, UHD, Iris) : profil PC_MODESTE choisi une fois tout seul (15/12 : 2-5 FPS en PC léger
## sur l'Intel HD 4600 de dev). Le joueur peut ensuite en changer dans Paramètres ; son choix est gardé.
func _profil_auto() -> void:
	if OS.has_feature("web"):   # version navigateur : toujours le profil WEB (graphismes simples, personnages légers)
		profil = "WEB"
		# physique à 30 pas par seconde (au lieu de 60) et 3 pas au plus par image : moins de calcul sur les petits PC
		Engine.physics_ticks_per_second = 30
		Engine.max_physics_steps_per_frame = 3
		return
	if OS.has_feature("android") or _options_lues.get("profil_auto_v1", false):
		return
	var gpu: String = RenderingServer.get_video_adapter_name().to_lower()
	if gpu.contains("intel") and (gpu.contains("hd") or gpu.contains("uhd") or gpu.contains("iris")):
		profil = "PC_MODESTE"
	_profil_auto_fait = true
	ecrire_options()

## Valeur d'un réglage du profil graphique courant (défaut si le profil ne le définit pas).
func reglage(cle: String, defaut: Variant) -> Variant:
	var pr: Dictionary = (load("res://PROFILES/quality_profiles.gd").PROFILES as Dictionary).get(profil, {})
	return pr.get(cle, defaut)

## Profils où l'on charge les modèles de personnages légers (soldats, Patrick en 3e personne).
func profil_leger() -> bool:
	return profil.begins_with("ANDROID") or profil == "PC_FORET_LEGERE" or profil == "PC_MODESTE" or profil == "WEB"

const NOMS_COURTS: Dictionary = {"kivunda": "Rutshuru (zone 1)", "mabila": "Walikale / Buleusa (zone 2)", "camps": "Camps ouest de Goma (zone 3)",
	"goma": "Goma (zone 4)", "pinga": "Pinga (zone 5)", "sud_kivu": "Minova (zone 6)"}

static func nom_court(id: String) -> String:
	return String(NOMS_COURTS.get(id, id))

static func nom_carte(id: String) -> String:
	for c in CARTES:
		if String(c[0]) == id:
			return String(c[1])
	return id

# ------------------------------------------------------------------ options
func ecrire_options() -> void:
	var d: Dictionary = {"profil": profil, "heure": heure, "heure_v2": true, "sensibilite": sensibilite, "nb_habitants": nb_habitants, "vue": vue,
		"touches": touches, "fps_v2": true, "profil_auto_v1": _profil_auto_fait or bool(_options_lues.get("profil_auto_v1", false))}
	for k in OPTIONS_EN_PLUS:
		d[k] = get(k)
	_appliquer_volume()
	var f: FileAccess = FileAccess.open(DOSSIER + "options.json", FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify(d, "\t"))

func _lire_options() -> void:
	var d: Dictionary = _lire_json(DOSSIER + "options.json")
	_options_lues = d
	if d.is_empty():
		if OS.has_feature("android"):
			profil = "ANDROID_FORET_LEGERE"
		return
	for k in OPTIONS_EN_PLUS:
		if not d.has(k):
			continue
		match typeof(get(k)):
			TYPE_BOOL: set(k, bool(d[k]))
			TYPE_INT: set(k, int(d[k]))
			TYPE_FLOAT: set(k, float(d[k]))
			_: set(k, String(d[k]))
	profil = String(d.get("profil", profil))
	heure = float(d.get("heure", heure))
	if is_equal_approx(heure, 10.5) and not d.has("heure_v2"):   # ancien réglage par défaut : on passe au matin
		heure = 7.25
	sensibilite = float(d.get("sensibilite", sensibilite))
	nb_habitants = int(d.get("nb_habitants", nb_habitants))
	vue = "tps" if String(d.get("vue", vue)) == "tps" else "fps"
	var tt: Variant = d.get("touches", {})
	if tt is Dictionary:
		for k in (tt as Dictionary).keys():
			touches[String(k)] = String((tt as Dictionary)[k])
	if not d.has("fps_v2"):   # version de test : compteur affiché même si l'ancien réglage était « non »
		afficher_fps = true

const OPTIONS_EN_PLUS: Array[String] = ["difficulte", "retour_arriere", "tactile", "joystick", "sens_tactile", "aide_visee", "vibrations",
	"afficher_fps", "sous_titres", "taille_sous_titres", "indicateur_tirs", "vol_general", "vol_musique", "vol_effets", "vol_voix", "langue", "arme_depart"]

## Commandes tactiles affichées ? (auto = seulement sur un écran tactile)
func tactile_actif() -> bool:
	if tactile == "oui":
		return true
	if tactile == "non":
		return false
	return OS.has_feature("android") or OS.has_feature("ios") or DisplayServer.is_touchscreen_available()

## Mode de la souris pendant le jeu : capturée au PC, libre avec les commandes tactiles.
func mode_souris_jeu() -> Input.MouseMode:
	return Input.MOUSE_MODE_VISIBLE if tactile_actif() else Input.MOUSE_MODE_CAPTURED

## Le jeu n'a qu'un bus audio pour l'instant : le volume général s'y applique.
func _appliquer_volume() -> void:
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(vol_general, 0.1) / 100.0))

## Correspondance carte de la campagne (campagne.json) -> carte du monde jouable.
static func carte_monde(id_campagne: String) -> String:
	return "camps" if id_campagne == "camps_goma" else id_campagne

# ------------------------------------------------------------------ sauvegardes
func _lire_json(chemin: String) -> Dictionary:
	if not FileAccess.file_exists(chemin):
		return {}
	var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(chemin))
	if v is Dictionary:
		return v as Dictionary
	return {}

## Écrit une sauvegarde. `etat` vient de Monde.etat_pour_sauvegarde(). `vignette` peut être nulle.
func ecrire(emplacement: String, etat: Dictionary, vignette: Image = null) -> bool:
	var d: Dictionary = etat.duplicate(true)
	d["version"] = VERSION
	d["emplacement"] = emplacement
	d["date_unix"] = Time.get_unix_time_from_system()
	d["date_texte"] = Time.get_datetime_string_from_system(false, true)
	var f: FileAccess = FileAccess.open(DOSSIER + emplacement + ".json", FileAccess.WRITE)
	if f == null:
		push_error("Sauvegarde impossible : " + DOSSIER + emplacement)
		return false
	f.store_string(JSON.stringify(d, "\t"))
	f.close()
	if vignette != null:
		vignette.save_png(DOSSIER + emplacement + ".png")
	return true

## Point de sauvegarde automatique : décale l'historique (auto_0 = le plus récent).
func ecrire_auto(etat: Dictionary, vignette: Image = null) -> void:
	var dir: DirAccess = DirAccess.open(DOSSIER)
	if dir == null:
		return
	for i in range(AUTO_MAX - 1, 0, -1):
		for ext in [".json", ".png"]:
			var src: String = "auto_%d%s" % [i - 1, ext]
			if dir.file_exists(src):
				dir.rename(src, "auto_%d%s" % [i, ext])
	if dir.file_exists("auto_0.png"):
		dir.remove("auto_0.png")
	ecrire("auto_0", etat, vignette)

func lire(emplacement: String) -> Dictionary:
	return _lire_json(DOSSIER + emplacement + ".json")

func vignette(emplacement: String) -> Texture2D:
	var p: String = DOSSIER + emplacement + ".png"
	if not FileAccess.file_exists(p):
		return null
	var img: Image = Image.load_from_file(ProjectSettings.globalize_path(p))
	if img == null:
		return null
	return ImageTexture.create_from_image(img)

## Liste des sauvegardes existantes, la plus récente d'abord : [{emplacement, nom, carte, date_texte, date_unix}].
func liste(filtre: String = "") -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var dir: DirAccess = DirAccess.open(DOSSIER)
	if dir == null:
		return out
	for f in dir.get_files():
		if not f.ends_with(".json") or f == "options.json":
			continue
		var emp: String = f.get_basename()
		if filtre != "" and not emp.begins_with(filtre):
			continue
		var d: Dictionary = lire(emp)
		if d.is_empty():
			continue
		out.append({"emplacement": emp, "nom": String(d.get("nom", emp)), "carte": String(d.get("carte", "")),
			"date_texte": String(d.get("date_texte", "")), "date_unix": float(d.get("date_unix", 0.0))})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["date_unix"]) > float(b["date_unix"]))
	return out

func plus_recente() -> String:
	var l: Array[Dictionary] = liste()
	return "" if l.is_empty() else String(l[0]["emplacement"])

func effacer(emplacement: String) -> void:
	var dir: DirAccess = DirAccess.open(DOSSIER)
	if dir == null:
		return
	for ext in [".json", ".png"]:
		if dir.file_exists(emplacement + ext):
			dir.remove(emplacement + ext)

# ------------------------------------------------------------------ navigation entre scènes
const SCENE_MONDE: String = "res://SCENES/monde.tscn"
const SCENE_MENU: String = "res://SCENES/menu_principal.tscn"

## Aller sur une carte (nouvelle arrivée). lieu_nom vide = départ de la carte.
func aller(id_carte: String, lieu_nom: String = "", titre_mission: String = "", titre_chapitre: String = "") -> void:
	if demo() and id_carte != CARTE_DEMO:   # la démo ne contient que Rutshuru / Kivunda
		id_carte = CARTE_DEMO
		lieu_nom = ""
	carte = id_carte
	lieu = lieu_nom
	mission = titre_mission
	chapitre = titre_chapitre
	a_charger = {}
	get_tree().paused = false
	get_tree().change_scene_to_file(SCENE_MONDE)

## Charger une sauvegarde. Si la carte est déjà ouverte, le monde applique l'état sans tout reconstruire.
func charger(emplacement: String) -> bool:
	var d: Dictionary = lire(emplacement)
	if d.is_empty():
		return false
	get_tree().paused = false
	var monde: Node = get_tree().current_scene
	if monde != null and monde.has_method("appliquer_sauvegarde") and String(monde.get("carte_id")) == String(d.get("carte", "")):
		monde.call("appliquer_sauvegarde", d)
		return true
	carte = String(d.get("carte", "kivunda"))
	lieu = ""
	a_charger = d
	get_tree().change_scene_to_file(SCENE_MONDE)
	return true

func menu_principal() -> void:
	get_tree().paused = false
	a_charger = {}
	get_tree().change_scene_to_file(SCENE_MENU)
