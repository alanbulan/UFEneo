class_name UfeRosterModel
extends RefCounted
var catalog: Dictionary
var entries: Array=[]
var filtered: Array=[]
var _availability: Dictionary = {}
func _init() -> void:
	catalog=UfeContentDatabase.read_json("res://content/roster/catalog.json")
	entries=UfeContentDatabase.read_json("res://content/roster/selection.json").entries
	filter()
func filter(category: String="all", era: String="all", series: String="all", mode: String="cpu") -> void:
	filtered.clear()
	for entry in entries:
		if category == "playable":
			if not selection_issue(entry.id, mode).is_empty(): continue
		elif category != "all" and category != entry.selection_category: continue
		if era != "all" and era != entry.era: continue
		if series != "all" and series not in entry.series_ids: continue
		filtered.append(entry)

func selection_issue(id: String, mode: String, form_id: String = "") -> String:
	if not _availability.has(id):
		var definition := _definition(id)
		var forms: Array[String] = []
		if _implemented(definition):
			for form in UfeFighterDisplay.select_forms(id):
				if form.implemented: forms.append(str(form.id))
		_availability[id] = {"ready":definition.get("playable", true) or definition.get("pilot_manual_ready", false),
			"training_only":not definition.get("playable", true) and not UfeBattleFormCatalog.battle_playable(id),
			"forms":forms}
	var availability: Dictionary = _availability[id]
	if availability.forms.is_empty(): return "该角色暂无开放形态"
	if not availability.ready: return "该角色尚未开放自由训练"
	if availability.training_only and mode != "training": return "该角色仅开放训练模式"
	if not form_id.is_empty() and form_id not in availability.forms: return "该形态未开放"
	return ""
func index_of(id: String) -> int:
	for i in range(filtered.size()):
		if filtered[i].id==id:return i
	return -1
static func implemented(id: String) -> bool:
	return _implemented(_definition(id))

static func _definition(id: String) -> Dictionary:
	var path:="res://content/fighters/%s/definition.json"%id
	return UfeContentDatabase.read_json(path) if FileAccess.file_exists(path) else {}

static func _implemented(data: Dictionary) -> bool:
	# 与核心加载器一致：最早实装角色未写该字段，准备中的角色显式为false。
	return not data.is_empty() and (bool(data.get("playable",true)) or bool(data.get("pilot_playable",false)))
