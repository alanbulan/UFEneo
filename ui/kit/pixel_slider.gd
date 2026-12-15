class_name PixelSlider
extends HSlider
signal committed
var dragging := false
var pending := false

func _init() -> void:
	theme=PixelPanel.NEO_THEME
	min_value=0
	max_value=100
	step=1
	texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST

func _ready() -> void:
	drag_started.connect(func():dragging=true)
	drag_ended.connect(func(_changed: bool):dragging=false;_commit())
	value_changed.connect(func(_value: float):
		pending=true
		if not dragging:_commit.call_deferred())
	focus_entered.connect(func():self_modulate=Color(1.35,1.35,1.05))
	focus_exited.connect(func():self_modulate=Color.WHITE)

func _commit() -> void:
	if not pending or dragging:return
	pending=false
	committed.emit()

func _exit_tree() -> void:
	dragging=false
	_commit()
