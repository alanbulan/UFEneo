class_name UfeAppHarness
extends RefCounted
## 主场景运行期挂载基类；app 层只依赖该抽象接口，不引用 tests/。


func parse_args(_app: Control, _args: PackedStringArray) -> void:
	pass


func override_matchup() -> Array:
	return []


func prepare_match(_simulation: UfeMatchDirector) -> void:
	pass


func configure_view(_view: UfeSideView) -> void:
	pass


func intro_ticks(default_ticks: int, _new_match: bool) -> int:
	return default_ticks


func after_start_match(_app: Control) -> void:
	pass


func after_ready(_app: Control) -> void:
	pass


func on_begin_match_from_front(_app: Control) -> void:
	pass


func before_physics(_app: Control, _tick: int) -> void:
	pass


func on_front_visible(_app: Control, _tick: int) -> void:
	pass


func before_simulation_step(_app: Control, _tick: int) -> void:
	pass


func override_inputs(_app: Control, _tick: int, first: UfeInputFrame, second: UfeInputFrame) -> Array:
	return [first, second]


func after_step(_app: Control, _tick: int) -> void:
	pass
