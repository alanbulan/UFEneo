class_name PixelArt
extends TextureRect
func _init(key: String="", target: Vector2=Vector2.ZERO) -> void:
	theme=PixelPanel.NEO_THEME
	texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	expand_mode=TextureRect.EXPAND_IGNORE_SIZE
	stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	custom_minimum_size=target
	if not key.is_empty():texture=theme.get_icon(key,"NeoKit")

static func stage_banner(parent: Control, stage_id: String, tint: Color=Color.WHITE) -> PixelArt:
	var banner:=PixelArt.new()
	banner.texture=load(UfeBattleStageCatalog.get_stage(stage_id).thumbnail)
	banner.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_COVERED
	banner.modulate=tint
	parent.add_child(banner)
	banner.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return banner

func set_feature(id: String, player: int) -> void:
	var data:=UfeFighterDisplay.feature_data(id)
	texture=UfeFighterDisplay.portrait(id) if data.is_empty() else load(data.portrait)
	face_player(player,bool(data.get("portrait_faces_left",false)))

func face_player(player: int, source_faces_left: bool=false) -> void:
	flip_h=(player==1)!=source_faces_left
	set_meta("display_player",player)

func displayed_foot_anchor() -> Vector2:
	var anchor: Vector2=get_meta("foot_anchor",Vector2(texture.get_width()/2.0,texture.get_height()))
	return Vector2(texture.get_width()-anchor.x if flip_h else anchor.x,anchor.y)
