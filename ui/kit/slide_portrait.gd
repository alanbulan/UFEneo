class_name SlidePortrait
extends Control
## 单个常驻图层：纹理从缓存即时更新，保持不透明并短距滑入。
var art:=PixelArt.new()
var current_id: String=""
var current_form: String=""
var tween: Tween
func _init() -> void:
	custom_minimum_size=Vector2(104,96)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	clip_contents=true
	add_child(art)
	art.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
func face_player(player: int) -> void:
	art.face_player(player)
func show_fighter(id: String, form_id: String = "") -> void:
	var resolved:=UfeFighterDisplay.resolved_id(id,form_id)
	if current_id==id and current_form==resolved:return
	var player:=int(art.get_meta("display_player",0))
	if tween!=null and tween.is_running():tween.kill()
	art.set_feature(resolved,player)
	art.material=UfeFighterDisplay.portrait_material(resolved)
	art.modulate.a=1
	if not current_id.is_empty():
		art.position.x=-9 if player==0 else 9
		tween=create_tween()
		tween.tween_property(art,"position:x",0.0,0.12).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	current_id=id
	current_form=resolved
