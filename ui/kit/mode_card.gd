extends PixelButton

const SCENES := {
	"cpu": ["coastal-sunset", "ultraman", "zetton"],
	"local": ["volcanic-rift", "ultraman-zero", "ultraman-taro"],
	"training": ["ultra-arena", "ultraseven"],
	"archive": ["light-country", "father-of-ultra", "mother-of-ultra", "ultraman-king"],
}
var mode: String
var image := Control.new()
var tween: Tween

func _init(title: String, action: String) -> void:
	super(title)
	mode=action
	size_flags_horizontal=Control.SIZE_EXPAND_FILL
	custom_minimum_size.y=84

func _ready() -> void:
	super()
	caption.offset_top=56
	caption.add_theme_font_size_override("font_size",16)
	image.mouse_filter=Control.MOUSE_FILTER_IGNORE
	image.clip_contents=true
	add_child(image)
	image.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	image.offset_left=5;image.offset_right=-5;image.offset_top=5;image.offset_bottom=-28
	var scene: Array=SCENES[mode]
	PixelArt.stage_banner(image,scene[0],Color("c9cfef"))
	for index in range(1,scene.size()):
		var portrait:=PixelArt.new()
		portrait.set_feature(scene[index],int(index==2))
		image.add_child(portrait)
		var edge:=68 if mode!="archive" else 54
		if index==3:edge=64
		portrait.size=Vector2(edge,edge)
		portrait.set_anchors_and_offsets_preset([Control.PRESET_TOP_LEFT,Control.PRESET_TOP_RIGHT,Control.PRESET_CENTER_TOP][index-1],Control.PRESET_MODE_KEEP_SIZE)
	if mode=="local":
		var versus:=PixelArt.new("vs");image.add_child(versus)
		versus.size=Vector2(42,24)
		versus.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM,Control.PRESET_MODE_KEEP_SIZE)
	if mode=="training":
		var combo:=InputGlyphs.new();image.add_child(combo)
		combo.show_input(6,UfeInputFrame.LIGHT|UfeInputFrame.HEAVY)
		combo.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
		combo.offset_right-=4;combo.offset_left-=4
	focus_entered.connect(_highlight)
	focus_exited.connect(_highlight)
	mouse_entered.connect(_highlight)
	mouse_exited.connect(_highlight)
	_highlight()

func _highlight() -> void:
	if tween!=null:tween.kill()
	var active:=has_focus() or is_hovered()
	tween=create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(image,"offset_top",0.0 if active else 5.0,0.12)
	tween.tween_property(image,"modulate",Color.WHITE if active else Color("ccd4e6"),0.12)
