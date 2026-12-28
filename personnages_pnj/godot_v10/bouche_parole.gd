# MAKILA – PNJ v10 : fait bouger la mâchoire (os « Jaw ») au rythme d'une voix enregistrée.
# Les animations Parler/Raconter/Parler_assis/Parler_emu/Crier/Rire ont déjà une bouche animée ;
# ce script sert quand une vraie voix (fichier audio) est jouée : la bouche suit alors le volume de la voix.
#
# Utilisation :
#   1. Créer un bus audio « Voix » avec l'effet AudioEffectSpectrumAnalyzer (Projet > Réglages audio).
#   2. Le lecteur de voix du PNJ (AudioStreamPlayer3D) joue sur ce bus.
#   3. Mettre ce script sur un Node enfant du PNJ et renseigner skeleton, animation_player et voix.
extends Node

@export var skeleton: Skeleton3D
@export var animation_player: AnimationMixer      # AnimationPlayer ou AnimationTree du PNJ
@export var voix: AudioStreamPlayer3D
@export var bus_voix := "Voix"
@export var ouverture_max_deg := 22.0              # crier ≈ 25, parler ≈ 12-18
@export var sensibilite := 9.0
@export var lissage := 18.0

var _jaw := -1
var _ouv := 0.0
var _analyseur: AudioEffectSpectrumAnalyzerInstance
var _repos: Quaternion
var _axe := Vector3.RIGHT

func _ready() -> void:
	_jaw = skeleton.find_bone("Jaw")
	if _jaw < 0:
		push_warning("Pas d'os Jaw : modèle antérieur à la v10 ?")
		return
	_repos = skeleton.get_bone_rest(_jaw).basis.get_rotation_quaternion()
	# axe X de la tête exprimé dans le repère de l'os Jaw (ouvrir = tourner autour)
	var tete := skeleton.get_bone_parent(_jaw)
	var rj := skeleton.get_bone_global_rest(_jaw).basis
	var rt := skeleton.get_bone_global_rest(tete).basis
	_axe = (rj.inverse() * rt * Vector3.RIGHT).normalized()
	var idx := AudioServer.get_bus_index(bus_voix)
	if idx >= 0 and AudioServer.get_bus_effect_count(idx) > 0:
		_analyseur = AudioServer.get_bus_effect_instance(idx, 0)
	if animation_player:
		animation_player.mixer_applied.connect(_appliquer)

func _process(delta: float) -> void:
	var cible := 0.0
	if voix and voix.playing and _analyseur:
		var m := _analyseur.get_magnitude_for_frequency_range(150.0, 3500.0)
		cible = clampf((m.x + m.y) * 0.5 * sensibilite, 0.0, 1.0)
	_ouv = lerpf(_ouv, cible, clampf(delta * lissage, 0.0, 1.0))
	if animation_player == null:
		_appliquer()

func _appliquer() -> void:
	if _jaw < 0 or not (voix and voix.playing):
		return   # sans voix : on laisse la bouche de l'animation
	var q := _repos * Quaternion(_axe, deg_to_rad(ouverture_max_deg) * _ouv)
	skeleton.set_bone_pose_rotation(_jaw, q)
