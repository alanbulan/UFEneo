class_name UfePlayerSettings
extends RefCounted
const PATH="user://settings.json"
const VOLUMES := {"sfx":0.8,"voice":0.8,"music":0.65}
const DIFFICULTIES := ["easy","normal","hard"]

static func _normalize(data: Dictionary) -> void:
	for key in VOLUMES:
		var value: Variant = data.get(key)
		data[key] = clampf(float(value),0,1) if (value is float or value is int) and is_finite(value) else VOLUMES[key]
	if data.get("ai_difficulty") not in DIFFICULTIES: data.ai_difficulty="normal"
	if not data.get("fullscreen") is bool: data.fullscreen=false
	for key in ["key_bindings","joy_bindings"]:
		if data.has(key) and not data[key] is Dictionary: data.erase(key)

static func values() -> Dictionary:
	var defaults: Dictionary={}
	if FileAccess.file_exists(PATH):
		var data=JSON.parse_string(FileAccess.get_file_as_string(PATH))
		if data is Dictionary:defaults=data
	_normalize(defaults)
	return defaults

static func _save(combined: Dictionary) -> Error:
	var temporary:=ProjectSettings.globalize_path(PATH+".tmp")
	var file:=FileAccess.open(temporary,FileAccess.WRITE)
	if file==null:return FileAccess.get_open_error()
	file.store_string(JSON.stringify(combined))
	file.flush()
	var error:=file.get_error()
	file.close()
	if error==OK:error=DirAccess.rename_absolute(temporary,ProjectSettings.globalize_path(PATH))
	if error!=OK:DirAccess.remove_absolute(temporary)
	return error

static func preview_volume(key: String, value: float) -> void:
	var bus:=AudioServer.get_bus_index("UFE_"+key)
	if bus>=0:AudioServer.set_bus_volume_db(bus,linear_to_db(clampf(value,0.0001,1.0)))

static func apply(data: Dictionary, persist: bool=true) -> Error:
	# 各设置页只提交自己的字段，保留键位、音量与其它已有偏好。
	var combined := values()
	combined.merge(data,true)
	_normalize(combined)
	if persist:
		var error:=_save(combined)
		if error!=OK:return error
	for key in VOLUMES:
		if not persist or data.has(key):preview_volume(key,combined[key])
	if not persist or data.has("fullscreen"):
		var mode:=DisplayServer.WINDOW_MODE_FULLSCREEN if combined.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode()!=mode:DisplayServer.window_set_mode(mode)
	if not persist or data.has("key_bindings") or data.has("joy_bindings"):
		UfeInputRouter.configure_values(combined)
	return OK
