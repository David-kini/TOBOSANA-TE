extends Node
## Enchaînement des cartes de la campagne (autoload « Campaign »).
## Chaque étape (mission) se joue sur une carte. Quand une mission se termine : écran de transition
## (lieu, date, phrase de liaison — plus tard une cinématique « retour à la base »), la carte suivante se charge
## en arrière-plan (ResourceLoader threadé) puis remplace la scène. Les cartes ne sont pas reliées par un chemin.
## Une étape dont la carte n'est pas encore construite est signalée puis sautée.

signal step_started(step: Dictionary)

const DATA: String = "res://CAMPAIGN/campagne.json"
const SAVE: String = "user://campagne_sauvegarde.json"

var maps: Dictionary = {}
var steps: Array = []
var index: int = -1
var _loading: String = ""
var _screen: TransitionScreen = null

func _ready() -> void:
	load_data()

func load_data() -> void:
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(DATA))
	if d is Dictionary:
		maps = d["cartes"]
		steps = d["etapes"]

func current() -> Dictionary:
	return steps[index] if index >= 0 and index < steps.size() else {}

func map_ready(map_id: String) -> bool:
	return maps.has(map_id) and String(maps[map_id]["etat"]) == "construite" and ResourceLoader.exists(String(maps[map_id]["scene"]))

## Prochaine étape jouable après i (saute les cartes à construire). -1 = fin de la campagne.
func next_playable(i: int) -> int:
	var j: int = i + 1
	while j < steps.size():
		if map_ready(String(steps[j]["carte"])):
			return j
		j += 1
	return -1

## Étapes sautées entre i et j (cartes pas encore construites), pour les annoncer à l'écran.
func skipped_between(i: int, j: int) -> Array:
	var out: Array = []
	var end: int = j if j >= 0 else steps.size()
	for k in range(i + 1, end):
		out.append(steps[k])
	return out

func new_game() -> void:
	go_to(next_playable(-1), [])

func continue_game() -> void:
	var i: int = 0
	if FileAccess.file_exists(SAVE):
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
		if d is Dictionary:
			i = int(d.get("etape", 0))
	go_to(i if map_ready(String(steps[i]["carte"])) else next_playable(i), [])

## À appeler par la mission quand elle est réussie.
func finish_mission() -> void:
	var j: int = next_playable(index)
	go_to(j, skipped_between(index, j))

func go_to(i: int, skipped: Array) -> void:
	if _screen == null:
		_screen = TransitionScreen.new()
		get_tree().root.add_child.call_deferred(_screen)
		await get_tree().process_frame
	if i < 0:
		_screen.show_card("Fin de la version 1", "", "", skipped)
		return
	var prev_map: String = String(current().get("carte", ""))
	index = i
	var st: Dictionary = steps[i]
	_save()
	_screen.show_card(String(st["chapitre"]) + " : " + String(st["titre"]), String(st["lieu"]) + " — " + String(st["date"]), String(st["transition"]), skipped)
	var map_id: String = String(st["carte"])
	if map_id == prev_map and get_tree().current_scene != null:
		# même carte : pas de rechargement, seulement l'écran de liaison
		await get_tree().create_timer(1.5).timeout
		_screen.hide_card()
		step_started.emit(st)
		return
	_loading = String(maps[map_id]["scene"])
	ResourceLoader.load_threaded_request(_loading)
	var t0: int = Time.get_ticks_msec()
	while ResourceLoader.load_threaded_get_status(_loading) == ResourceLoader.THREAD_LOAD_IN_PROGRESS or Time.get_ticks_msec() - t0 < 1500:
		_screen.set_progress(minf(1.0, float(Time.get_ticks_msec() - t0) / 1500.0))
		await get_tree().process_frame
	var ps: PackedScene = ResourceLoader.load_threaded_get(_loading)
	get_tree().change_scene_to_packed(ps)
	await get_tree().process_frame
	await get_tree().process_frame
	_screen.hide_card()
	step_started.emit(st)

func _save() -> void:
	var f: FileAccess = FileAccess.open(SAVE, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify({"etape": index, "id": steps[index]["id"]}))
